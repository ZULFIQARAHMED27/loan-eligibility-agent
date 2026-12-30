import pytest

from app.config import ELIGIBILITY_CONFIG
from app.eligibility_engine import run_eligibility_checks


def test_valid_application_is_approved_with_full_score(application):
    result = run_eligibility_checks(application())
    assert result.final_verdict == "APPROVED"
    assert result.eligibility_score == 100
    assert result.failed_checks == []
    assert len(result.decision_trace) == 6


@pytest.mark.parametrize(
    "changes, verdict",
    [
        ({"credit_score": 649}, "REJECTED"),
        ({"credit_score": 650}, "APPROVED"),
        ({"age": 20}, "REJECTED"),
        ({"age": 21}, "APPROVED"),
        ({"age": 60}, "APPROVED"),
        ({"age": 61}, "REJECTED"),
        ({"annual_income": 299999}, "REJECTED"),
        ({"annual_income": 300000}, "APPROVED"),
        ({"total_monthly_emi": 20000}, "APPROVED"),
        ({"total_monthly_emi": 20001}, "REJECTED"),
    ],
)
def test_documented_thresholds(application, changes, verdict):
    assert run_eligibility_checks(application(**changes)).final_verdict == verdict


@pytest.mark.parametrize(
    "changes, check, message, score",
    [
        ({"kyc_verified": False}, "KYC Verification", "KYC not verified", 85),
        ({"age": 70}, "Age Eligibility", "Age not within allowed range", 85),
        ({"annual_income": 1}, "Income Threshold", "Income below threshold", 85),
        ({"credit_score": 400}, "Credit Score", "Low credit score", 80),
        ({"total_monthly_emi": 45000}, "Debt-to-Income Ratio", "Debt-to-Income ratio too high", 85),
        ({"recent_default": True}, "Recent Loan Default", "Recent loan default detected", 80),
    ],
)
def test_one_failed_check_rejects(application, changes, check, message, score):
    result = run_eligibility_checks(application(**changes))
    assert result.final_verdict == "REJECTED"
    assert result.failed_checks == [message]
    assert [t["check"] for t in result.decision_trace if t["status"] == "FAIL"] == [check]
    assert result.eligibility_score == score


@pytest.mark.parametrize(
    "setting, value",
    [
        ("min_age", 31),
        ("max_age", 29),
        ("min_annual_income", 600001),
        ("min_credit_score", 721),
        ("max_dti", 0.29),
    ],
)
def test_changing_the_config_changes_the_decision(application, monkeypatch, setting, value):
    assert run_eligibility_checks(application()).final_verdict == "APPROVED"
    monkeypatch.setitem(ELIGIBILITY_CONFIG, setting, value)
    assert run_eligibility_checks(application()).final_verdict == "REJECTED"


def test_no_monthly_income_is_rejected_even_without_emi(application):
    result = run_eligibility_checks(application(monthly_income=0, total_monthly_emi=0))
    assert result.failed_checks == ["Debt-to-Income ratio too high"]
