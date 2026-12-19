from swiggy_assistant.escalation import TRIGGERS
from swiggy_assistant.prompts import build_system_instructions


def test_prompt_excludes_internal_and_archived(kb):
    block = kb.prompt_block()
    for art in kb.articles:
        tag = f"[{art.id}]"
        if art.audience == "INTERNAL" or art.status == "ARCHIVED":
            assert tag not in block, f"{art.id} must not be sent to the model"
        else:
            assert tag in block


def test_prompt_has_no_secrets(kb):
    prompt = build_system_instructions(kb)
    for t in TRIGGERS.values():
        if t["desk"] != "Tier-1 live agent":
            assert t["desk"] not in prompt
    for secret in ["INR 400", "Tier-2", "3 minutes", "25 minutes"]:
        assert secret not in prompt


def test_conflict_article_is_flagged(kb):
    assert "[CAN-01] (CONFLICT-FLAGGED)" in kb.prompt_block()


def test_archived_article_is_not_citable(kb):
    assert not kb.get("REF-06").is_citable
    assert kb.get("DEL-02").is_citable
