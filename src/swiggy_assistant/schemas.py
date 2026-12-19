"""Structured output the model must return (enforced with Gemini's JSON schema mode)."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Confidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class EscalationCode(str, Enum):
    NONE = "NONE"
    E1 = "E1"
    E2 = "E2"
    E3 = "E3"
    E4 = "E4"
    E5 = "E5"
    E6 = "E6"
    E7 = "E7"
    E8 = "E8"


class AssistantResponse(BaseModel):
    """The five fields every reply must contain."""

    reply: str = Field(description="Customer-facing text. Plain, polite, within 120 words, no emoji, no article IDs.")
    sources: list[str] = Field(description="IDs of the ACTIVE articles the reply uses, for example ['DEL-02']. Empty if none.")
    confidence: Confidence = Field(description="HIGH, MEDIUM or LOW, chosen by the confidence rules.")
    escalation: EscalationCode = Field(description="E1 to E8 if a trigger applies, otherwise NONE.")
    internal_note: str = Field(description="One or two lines for the human agent: which articles were used or skipped and why this confidence.")
