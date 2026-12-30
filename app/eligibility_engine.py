from app.rules import RULES
from app.state import LoanApplicationState


def run_eligibility_checks(state: LoanApplicationState) -> LoanApplicationState:
    score = 0
    failed_checks = []
    trace = []

    for rule in RULES:
        if rule.passes(state):
            score += rule.points
            trace.append({"check": rule.name, "status": "PASS"})
        else:
            failed_checks.append(rule.failure_message)
            trace.append({"check": rule.name, "status": "FAIL"})

    state.eligibility_score = score
    state.failed_checks = failed_checks
    state.decision_trace = trace
    state.final_verdict = "APPROVED" if not failed_checks else "REJECTED"

    return state
