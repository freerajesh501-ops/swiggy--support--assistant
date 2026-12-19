"""Mask personal data before it reaches the model, the logs or a human agent."""

from __future__ import annotations

import re

CARD_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
OTP_RE = re.compile(r"\b(otp|one[- ]time password|code|pin)\b([^0-9\n]{0,20})(\d{4,8})\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[ -]?)?([6-9]\d{9})(?!\d)")
PASSWORD_RE = re.compile(r"\b(password|passcode)\b(\s*(?:is|=|:)\s*)(\S+)", re.IGNORECASE)


def _mask_card(match: re.Match) -> str:
    digits = re.sub(r"\D", "", match.group(0))
    if not 13 <= len(digits) <= 19:
        return match.group(0)
    return f"[CARD ENDING {digits[-4:]}]"


def mask_text(text: str) -> str:
    """Return the text with card numbers, OTPs, passwords and phone numbers masked."""
    text = CARD_RE.sub(_mask_card, text)
    text = OTP_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED OTP]", text)
    text = PASSWORD_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED PASSWORD]", text)
    text = PHONE_RE.sub(lambda m: "XXXXXX" + m.group(1)[-4:], text)
    return text


def find_phone_masked(text: str) -> str | None:
    """First phone number in the text, masked to its last 4 digits."""
    m = PHONE_RE.search(text)
    return "XXXXXX" + m.group(1)[-4:] if m else None


def contains_sensitive(text: str) -> bool:
    return mask_text(text) != text
