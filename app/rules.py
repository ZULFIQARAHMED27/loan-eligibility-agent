"""The eligibility rules. Every threshold comes from ELIGIBILITY_CONFIG."""

from dataclasses import dataclass
from typing import Callable

from app.config import ELIGIBILITY_CONFIG
from app.state import LoanApplicationState


def check_kyc(state: LoanApplicationState) -> bool:
    return state.kyc_verified


def check_age(state: LoanApplicationState) -> bool:
    return ELIGIBILITY_CONFIG["min_age"] <= state.age <= ELIGIBILITY_CONFIG["max_age"]


def check_income(state: LoanApplicationState) -> bool:
    return state.annual_income >= ELIGIBILITY_CONFIG["min_annual_income"]


def check_credit_score(state: LoanApplicationState) -> bool:
    return state.credit_score >= ELIGIBILITY_CONFIG["min_credit_score"]


def check_dti(state: LoanApplicationState) -> bool:
    # With no monthly income there is nothing to repay a loan from, and the
    # ratio is undefined, so the check fails even when the EMI is also 0.
    if state.monthly_income <= 0:
        return False
    return state.total_monthly_emi / state.monthly_income <= ELIGIBILITY_CONFIG["max_dti"]


def check_recent_default(state: LoanApplicationState) -> bool:
    return not state.recent_default


@dataclass(frozen=True)
class Rule:
    name: str
    passes: Callable[[LoanApplicationState], bool]
    points: int
    failure_message: str


# Points add up to 100. The score is informational: the verdict depends only on
# whether every rule passes.
RULES = [
    Rule("KYC Verification", check_kyc, 15, "KYC not verified"),
    Rule("Age Eligibility", check_age, 15, "Age not within allowed range"),
    Rule("Income Threshold", check_income, 15, "Income below threshold"),
    Rule("Credit Score", check_credit_score, 20, "Low credit score"),
    Rule("Debt-to-Income Ratio", check_dti, 15, "Debt-to-Income ratio too high"),
    Rule("Recent Loan Default", check_recent_default, 20, "Recent loan default detected"),
]
