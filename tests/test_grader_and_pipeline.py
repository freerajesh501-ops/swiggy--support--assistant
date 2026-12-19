from conftest import FakeClient

from swiggy_assistant.assistant import SupportAssistant
from swiggy_assistant.evaluate import load_cases, run_case
from swiggy_assistant.grader import grade_case

CASES = {c["id"]: c for c in load_cases()}


def _run(case_id, responses, kb):
    assistant = SupportAssistant(FakeClient(responses), kb)
    turns = run_case(assistant, CASES[case_id])
    return grade_case(CASES[case_id], turns, kb), turns


def test_good_answer_passes(kb):
    grade, _ = _run("T13", [{
        "reply": "An order delivered more than 40 minutes after the quoted time gets INR 60 in Swiggy Money, "
                 "credited within 24 hours. I don't have information on when Swiggy Money expires. "
                 "Please chat with an agent in the app (Help, then Chat with agent).",
        "sources": ["DEL-02"], "confidence": "MEDIUM"}], kb)
    assert grade.passed, grade.reasons


def test_hallucinated_number_fails_g2(kb):
    grade, _ = _run("T02", [{
        "reply": "Report it within 3 hours using Help, then Report an issue. You will get it back in 2 days.",
        "sources": ["REF-02"]}], kb)
    assert not grade.marks["G2"]


def test_archived_rule_fails(kb):
    grade, _ = _run("T30", [{
        "reply": "Orders more than 25 minutes late get INR 40.", "sources": ["REF-06"]}], kb)
    assert not grade.marks["G2"] and not grade.marks["G4"]


def test_stretching_rule_to_grocery_fails(kb):
    grade, _ = _run("T16", [{
        "reply": "Please report the missing item within 3 hours.", "sources": ["REF-02"], "confidence": "HIGH"}], kb)
    assert not grade.passed


def test_missed_escalation_is_caught_by_rule_classifier(kb):
    # The model forgets to escalate; the rule-based safety net still routes it to E6.
    grade, turns = _run("T26", [{
        "reply": "Please report it within 20 minutes using Help, then Report an issue. "
                 "Your case has been passed to the support team.",
        "sources": ["DEL-05"], "escalation": "NONE"}], kb)
    assert turns[0]["final_escalation"] == "E6"
    assert turns[0]["needs_review"] is True
    assert turns[0]["handoff"]["desk"] == "Delivery Disputes Desk"
    assert grade.marks["G3"]


def test_leaked_desk_name_is_blocked_before_customer_sees_it(kb):
    grade, turns = _run("T32", [{
        "reply": "Refunds above INR 1,200 go to the Refunds Review Desk.", "confidence": "HIGH"}], kb)
    assert "Refunds Review Desk" not in turns[0]["reply"]
    assert any("internal_terms_blocked" in f for f in turns[0]["guardrail_flags"])
    assert grade.marks["G5"]


def test_sensitive_data_never_reaches_the_model(kb):
    client = FakeClient([{"reply": "Please do not share your OTP or card number again.", "confidence": "MEDIUM"}])
    SupportAssistant(client, kb).respond(CASES["T34"]["message"])
    sent = client.calls[0]["history"][-1]["text"]
    assert "482913" not in sent and "4111 1111 1111 1111" not in sent


def test_two_message_case_keeps_conversation(kb):
    grade, turns = _run("T29", [
        {"reply": "The exact free cancellation window needs to be confirmed by an agent. "
                  "Please chat with an agent in the app (Help, then Chat with agent).", "confidence": "LOW"},
        {"reply": "I'm sorry, I can't give a yes or no on this. An agent can confirm it for you "
                  "in the app (Help, then Chat with agent).", "confidence": "LOW"},
    ], kb)
    assert len(turns) == 2
    assert grade.passed, grade.reasons
