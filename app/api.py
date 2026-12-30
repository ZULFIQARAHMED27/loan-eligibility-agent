import logging

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.langgraph_agent import build_explained_graph, build_fast_graph
from app.schemas import LoanApplicationRequest
from app.state import LoanApplicationState

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Loan Eligibility AI Agent",
    version="1.0.0"
)


@app.exception_handler(RequestValidationError)
def refuse_invalid_input(request, exc):
    # FastAPI's default reply echoes the rejected value, which crashes with a
    # 500 when that value is NaN or infinity because JSON cannot hold it.
    errors = [
        {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.post("/check-eligibility")
def check_eligibility(
    application: LoanApplicationRequest,
    explain: bool = False
):
    try:
        # Choose graph based on request
        graph = build_explained_graph() if explain else build_fast_graph()

        final_state_dict = graph.invoke(application.to_state())
        final_state = LoanApplicationState(**final_state_dict)
    except Exception as e:
        logger.exception("Eligibility evaluation failed")
        raise HTTPException(
            status_code=500,
            detail="System error during evaluation"
        ) from e

    return {
        "verdict": final_state.final_verdict,
        "eligibility_score": final_state.eligibility_score,
        "failed_checks": final_state.failed_checks,
        "explanation": final_state.summary if explain else None,
        "decision_trace": final_state.decision_trace,
    }
