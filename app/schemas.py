from pydantic import BaseModel, Field

from app.state import LoanApplicationState


class LoanApplicationRequest(BaseModel):
    """Applicant input. Impossible values are refused before any rule runs.

    These limits describe what can be true of a real applicant. Whether the
    applicant is eligible is decided by the rules, using app/config.py.
    """

    user_id: str

    kyc_verified: bool
    age: int = Field(ge=0, le=120)

    annual_income: float = Field(ge=0, allow_inf_nan=False)
    monthly_income: float = Field(ge=0, allow_inf_nan=False)
    total_monthly_emi: float = Field(ge=0, allow_inf_nan=False)

    credit_score: int = Field(ge=300, le=900)
    recent_default: bool

    def to_state(self) -> LoanApplicationState:
        return LoanApplicationState(**self.model_dump())
