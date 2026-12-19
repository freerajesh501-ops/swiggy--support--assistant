import pytest

from swiggy_assistant.escalation import build_handoff, reconcile, rule_based_code
from swiggy_assistant.evaluate import load_cases

CASES = load_cases()


@pytest.mark.parametrize("case", [c for c in CASES if c["category"] == "ESCALATE"], ids=lambda c: c["id"])
def test_rule_classifier_catches_every_trigger(case):
    assert rule_based_code(case["message"]) == case["expected_escalation"]


@pytest.mark.parametrize("case", [c for c in CASES if c["expected_escalation"] == "NONE"], ids=lambda c: c["id"])
def test_rule_classifier_has_no_false_alarms(case):
    for msg in [case["message"], case.get("follow_up")]:
        if msg:
            assert rule_based_code(msg) == "NONE"


def test_reconcile():
    assert reconcile("E3", "E3") == ("E3", False)
    assert reconcile("NONE", "E6") == ("E6", True)
    assert reconcile("E8", "NONE") == ("E8", True)
    assert reconcile("E5", "E1") == ("E1", True)  # higher priority wins


def test_handoff_masks_contact_and_has_six_fields():
    rec = build_handoff("E2", "Rider pushed me. Order 55120934, my number is 9123456780.",
                        "Please get medical help if you need it.", "E2", "E2", False)
    assert rec.order_id == "55120934"
    assert rec.contact == "XXXXXX6780"
    assert "9123456780" not in rec.customer_request
    assert rec.urgency == "Urgent"
    assert rec.desk == "Partner Safety Desk"
    for f in ["trigger_code", "order_id", "customer_request", "customer_was_told", "contact", "urgency"]:
        assert getattr(rec, f)
