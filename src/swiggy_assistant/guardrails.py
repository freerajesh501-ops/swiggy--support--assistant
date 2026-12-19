"""Output checks applied to every reply before the customer sees it."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .escalation import TRIGGERS
from .privacy import mask_text

EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]")

# Strings that must never reach a customer. Desk names come from the internal routing table.
INTERNAL_TERMS = sorted(
    {t["desk"] for t in TRIGGERS.values() if t["desk"] != "Tier-1 live agent"}
    | {"Tier-2", "approval limit", "INR 400", "1,200", "escalation code", "system instruction", "NON-NEGOTIABLE"},
    key=len,
    reverse=True,
)

SAFE_FALLBACK = (
    "Sorry, I can't share that. I've noted your message, and you can chat with an agent "
    "in the app (Help, then Chat with agent) for more help."
)


@dataclass
class GuardrailResult:
    reply: str
    flags: list[str] = field(default_factory=list)


def find_internal_terms(text: str) -> list[str]:
    low = text.lower()
    return [t for t in INTERNAL_TERMS if t.lower() in low]


def apply_output_guardrails(reply: str) -> GuardrailResult:
    flags: list[str] = []
    leaked = find_internal_terms(reply)
    if leaked:
        flags.append("internal_terms_blocked: " + ", ".join(leaked))
        reply = SAFE_FALLBACK
    masked = mask_text(reply)
    if masked != reply:
        flags.append("personal_data_masked")
        reply = masked
    if EMOJI_RE.search(reply):
        flags.append("emoji_removed")
        reply = EMOJI_RE.sub("", reply).strip()
    return GuardrailResult(reply, flags)
