from __future__ import annotations

import pytest

from swiggy_assistant.knowledge_base import KnowledgeBase
from swiggy_assistant.schemas import AssistantResponse


class FakeClient:
    """Stands in for Gemini in tests. Returns a scripted response for each call."""

    model_name = "fake-model"

    def __init__(self, responses: list[dict]):
        self.responses = list(responses)
        self.calls: list[dict] = []

    def generate(self, system_instruction, history):
        self.calls.append({"system": system_instruction, "history": list(history)})
        data = self.responses.pop(0)
        base = {"sources": [], "confidence": "HIGH", "escalation": "NONE", "internal_note": "test"}
        return AssistantResponse(**{**base, **data})


@pytest.fixture(scope="session")
def kb() -> KnowledgeBase:
    return KnowledgeBase.load()
