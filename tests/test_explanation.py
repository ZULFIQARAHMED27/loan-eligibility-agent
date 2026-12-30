import json

import pytest

from app import explanation_agent
from app.eligibility_engine import run_eligibility_checks
from app.explanation_agent import generate_explanation

REJECTED = "The loan eligibility decision was REJECTED."
LOW_SCORE = "The Credit Score check failed: Low credit score."


@pytest.fixture
def explain(monkeypatch, application):
    """Explain an application rejected for its credit score, given a fake model reply."""

    def run(reply):
        def fake_chat(**kwargs):
            if isinstance(reply, Exception):
                raise reply
            content = reply if isinstance(reply, str) else json.dumps({"summary_points": reply})
            return {"message": {"content": content}}

        monkeypatch.setattr(explanation_agent.ollama, "chat", fake_chat)
        return generate_explanation(run_eligibility_checks(application(credit_score=500)))

    return run


def test_known_facts_are_shown_in_the_models_order(explain):
    assert explain([LOW_SCORE, REJECTED]) == f"• {LOW_SCORE}\n• {REJECTED}"


@pytest.mark.parametrize(
    "reply",
    [
        ["Verdict is APPROVED"],
        [REJECTED, LOW_SCORE, "The applicant qualifies for the loan."],
        [REJECTED, LOW_SCORE, "The Credit Score check passed."],
        [REJECTED],
        [LOW_SCORE],
        [],
        [REJECTED, LOW_SCORE, 5],
        "not json",
        "[]",
        ConnectionError("Ollama is not running"),
    ],
)
def test_bad_replies_use_the_fallback(explain, reply):
    lines = explain(reply).split("\n")
    assert lines[:2] == [f"• {REJECTED}", f"• {LOW_SCORE}"]
    assert lines[-1] == "• The final eligibility score was 80."
    assert "APPROVED" not in "\n".join(lines)


def test_fallback_for_an_approved_application(monkeypatch, application):
    def offline(**kwargs):
        raise ConnectionError

    monkeypatch.setattr(explanation_agent.ollama, "chat", offline)
    text = generate_explanation(run_eligibility_checks(application()))
    assert text.startswith("• The loan eligibility decision was APPROVED.")
    assert "failed" not in text
