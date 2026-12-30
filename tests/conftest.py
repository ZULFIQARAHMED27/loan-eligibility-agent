import pytest

from app.state import LoanApplicationState

VALID_APPLICATION = {
    "user_id": "TEST",
    "kyc_verified": True,
    "age": 30,
    "annual_income": 600000,
    "monthly_income": 50000,
    "total_monthly_emi": 15000,
    "credit_score": 720,
    "recent_default": False,
}


@pytest.fixture
def payload():
    """Build a valid request body, with any fields overridden."""
    return lambda **changes: {**VALID_APPLICATION, **changes}


@pytest.fixture
def application(payload):
    """Build a valid application state, with any fields overridden."""
    return lambda **changes: LoanApplicationState(**payload(**changes))
