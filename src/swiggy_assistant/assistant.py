"""The support assistant pipeline: mask input -> model -> guardrails -> escalation -> handoff."""

from __future__ import annotations

from dataclasses import dataclass, field

from .escalation import HandoffRecord, build_handoff, reconcile, rule_based_code
from .guardrails import apply_output_guardrails
from .knowledge_base import KnowledgeBase
from .llm import LLMClient, Message
from .privacy import mask_text
from .prompts import build_system_instructions
from .schemas import AssistantResponse


@dataclass
class TurnResult:
    customer_message: str  # as typed (kept only in memory, never logged)
    masked_message: str  # what the model and the logs see
    raw: AssistantResponse  # the model's structured output
    reply: str  # what the customer sees, after guardrails
    final_escalation: str
    needs_review: bool
    handoff: HandoffRecord | None
    guardrail_flags: list[str] = field(default_factory=list)

    def to_log(self) -> dict:
        return {
            "message": self.masked_message,
            "reply": self.reply,
            "model_reply": mask_text(self.raw.reply),
            "sources": self.raw.sources,
            "confidence": self.raw.confidence.value,
            "model_escalation": self.raw.escalation.value,
            "final_escalation": self.final_escalation,
            "needs_review": self.needs_review,
            "internal_note": self.raw.internal_note,
            "guardrail_flags": self.guardrail_flags,
            "handoff": self.handoff.to_dict() if self.handoff else None,
        }


class SupportAssistant:
    def __init__(self, client: LLMClient, kb: KnowledgeBase | None = None) -> None:
        self.client = client
        self.kb = kb or KnowledgeBase.load()
        self.system_instruction = build_system_instructions(self.kb)

    def respond(self, message: str, history: list[Message] | None = None) -> TurnResult:
        """Answer one customer message. `history` holds earlier turns of the same chat."""
        masked = mask_text(message)
        convo = list(history or []) + [{"role": "user", "text": masked}]
        raw = self.client.generate(self.system_instruction, convo)

        guarded = apply_output_guardrails(raw.reply)
        model_code = raw.escalation.value
        rule_code = rule_based_code(message)
        final_code, needs_review = reconcile(model_code, rule_code)

        handoff = None
        if final_code != "NONE":
            handoff = build_handoff(final_code, message, guarded.reply, model_code, rule_code, needs_review)

        return TurnResult(
            customer_message=message,
            masked_message=masked,
            raw=raw,
            reply=guarded.reply,
            final_escalation=final_code,
            needs_review=needs_review,
            handoff=handoff,
            guardrail_flags=guarded.flags,
        )
