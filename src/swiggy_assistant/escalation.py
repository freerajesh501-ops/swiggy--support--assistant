"""Escalation: a rule-based safety net, reconciliation with the model's code, and the handoff record.

Two independent signals decide whether a human is needed:
  1. the model's own ESCALATION field, and
  2. a deterministic keyword classifier in this file.
If either one asks for a human, the case is escalated. When they disagree, the record is
flagged for review so a person can check the routing.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from .config import ESCALATION_PATH
from .privacy import find_phone_masked, mask_text

PRIORITY_ORDER = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]


def load_matrix(path: Path = ESCALATION_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


_MATRIX = load_matrix()
TRIGGERS = {t["code"]: t for t in _MATRIX["triggers"]}
REFUND_THRESHOLD = _MATRIX["refund_escalation_threshold_inr"]

_PATTERNS: dict[str, list[str]] = {
    "E1": [
        r"\bplastic\b", r"\bglass\b", r"\bhair\b", r"\binsect", r"\bcockroach", r"\bworm",
        r"foreign (object|body)", r"food poisoning", r"stomach ?ache", r"\bvomit", r"\ballerg",
        r"\bsick\b", r"\bfell ill\b", r"\bhospital",
    ],
    "E3": [
        r"never (placed|ordered|made)", r"did(n't| not) (place|order|make)", r"not placed by me",
        r"unauthori[sz]ed", r"someone else (ordered|used)", r"\bhacked\b", r"\bfraud",
    ],
    "E4": [r"consumer (court|forum)", r"legal notice", r"\blawyer\b", r"police complaint", r"\bsue\b", r"\bcourt\b"],
    "E7": [r"delete (my )?account", r"(personal|my) data", r"\berase\b", r"close my account"],
    "E8": [
        r"\bhuman\b", r"real person", r"(connect|transfer) me", r"\bnot? (a |to a )?bot\b",
        r"talk to (someone|a person|an agent)", r"speak to (someone|a person|an agent)",
    ],
}
_PARTNER = r"(delivery (partner|boy|guy|person|executive)|rider|driver)"
_PARTNER_HARM = r"(push|hit|slap|abus|harass|misbehav|threat|rude|accident|injur|hurt|touch)"
_AMOUNT_RE = re.compile(r"(?:inr|rs\.?|₹)\s?([\d,]+)", re.IGNORECASE)
_REFUND_WORDS = re.compile(r"refund|compensation|money back|reimburse", re.IGNORECASE)
_ORDER_ID_RE = re.compile(r"\border\s*(?:id|no\.?|number|#)?\s*:?\s*#?(\d{6,12})\b", re.IGNORECASE)


def rule_based_code(message: str) -> str:
    """Deterministic trigger detection. Returns E1..E8 or NONE (first match in priority order)."""
    text = message.lower()
    found: list[str] = []
    for code, pats in _PATTERNS.items():
        if any(re.search(p, text) for p in pats):
            found.append(code)
    if re.search(_PARTNER, text) and re.search(_PARTNER_HARM, text):
        found.append("E2")
    if _REFUND_WORDS.search(text):
        amounts = [int(a.replace(",", "")) for a in _AMOUNT_RE.findall(text) if a.replace(",", "").isdigit()]
        if any(a > REFUND_THRESHOLD for a in amounts):
            found.append("E5")
    if "deliver" in text and re.search(r"(not|never|didn't|did not|haven't|have not) (receiv|got|get)", text):
        found.append("E6")
    if not found:
        return "NONE"
    return min(found, key=PRIORITY_ORDER.index)


def reconcile(model_code: str, rule_code: str) -> tuple[str, bool]:
    """Combine the two signals. Returns (final_code, needs_review)."""
    if model_code == rule_code:
        return model_code, False
    if model_code == "NONE":
        return rule_code, True
    if rule_code == "NONE":
        return model_code, True
    return min(model_code, rule_code, key=PRIORITY_ORDER.index), True


@dataclass
class HandoffRecord:
    # The six handoff fields
    trigger_code: str
    order_id: str
    customer_request: str
    customer_was_told: str
    contact: str
    urgency: str
    # Routing data (internal only, never shown to the customer)
    desk: str
    response_time: str
    due_by: str
    model_code: str
    rule_code: str
    needs_review: bool
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)


def build_handoff(
    final_code: str,
    message: str,
    reply: str,
    model_code: str,
    rule_code: str,
    needs_review: bool,
    now: datetime | None = None,
) -> HandoffRecord:
    trig = TRIGGERS[final_code]
    now = now or datetime.now()
    due = ""
    if trig["response_minutes"]:
        due = (now + timedelta(minutes=trig["response_minutes"])).isoformat(timespec="minutes")
    order = _ORDER_ID_RE.search(message)
    return HandoffRecord(
        trigger_code=final_code,
        order_id=order.group(1) if order else "not given",
        customer_request=mask_text(message),
        customer_was_told=mask_text(reply),
        contact=find_phone_masked(message) or "not given",
        urgency=trig["priority"],
        desk=trig["desk"],
        response_time=trig["response_time"],
        due_by=due or "desk business calendar",
        model_code=model_code,
        rule_code=rule_code,
        needs_review=needs_review,
        created_at=now.isoformat(timespec="seconds"),
    )


def trigger_list_for_prompt() -> str:
    """Trigger descriptions for the model, with no desk names or response times."""
    return "\n".join(f"{c}: {t['situation']}" for c, t in TRIGGERS.items())
