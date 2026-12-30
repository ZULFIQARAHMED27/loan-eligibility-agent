import json
import logging
import os

os.environ["OLLAMA_NO_CUDA"] = "1"

import ollama

from app.rules import RULES
from app.state import LoanApplicationState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a deterministic explanation engine.\n"
    "You are given a list of facts about a loan eligibility decision.\n"
    "Choose the facts that best explain the decision and order them clearly.\n\n"
    "Rules:\n"
    "- Copy each fact exactly, word for word\n"
    "- Always include every fact listed under required_facts\n"
    "- Do NOT add, reword or interpret anything\n"
    '- Output MUST be valid JSON: {"summary_points": ["fact", ...]}\n'
)


def build_facts(state: LoanApplicationState) -> tuple[list[str], list[str]]:
    """Return (required, optional) facts, written by code from the engine's result."""
    failure_messages = {rule.name: rule.failure_message for rule in RULES}

    required = [f"The loan eligibility decision was {state.final_verdict}."]
    optional = []
    for item in state.decision_trace:
        if item["status"] == "PASS":
            optional.append(f"The {item['check']} check passed.")
        else:
            required.append(
                f"The {item['check']} check failed: {failure_messages[item['check']]}."
            )
    optional.append(f"The final eligibility score was {state.eligibility_score}.")
    return required, optional


def validate_points(raw: str, required: list[str], optional: list[str]) -> list[str]:
    """Accept a model reply only if it is made up entirely of known facts.

    Matching whole facts, rather than blocking suspicious words, means a reply
    cannot contradict the verdict however it is phrased. Leaving out the verdict
    or a failed check is refused too, because that would also mislead.
    """
    points = json.loads(raw)["summary_points"]
    allowed = {*required, *optional}

    unknown = [p for p in points if p not in allowed]
    if unknown:
        raise ValueError(f"Reply contains statements that are not known facts: {unknown}")

    missing = [f for f in required if f not in points]
    if missing:
        raise ValueError(f"Reply leaves out required facts: {missing}")

    return list(dict.fromkeys(points))


def generate_explanation(state: LoanApplicationState) -> str:
    required, optional = build_facts(state)

    # Ollama uses this schema to limit what the model can generate. The reply is
    # still validated below, so correctness does not depend on it.
    schema = {
        "type": "object",
        "properties": {
            "summary_points": {
                "type": "array",
                "items": {"type": "string", "enum": required + optional},
            }
        },
        "required": ["summary_points"],
    }

    try:
        response = ollama.chat(
            model="mistral:7b-instruct-q4_K_M",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(
                        {"required_facts": required, "optional_facts": optional}
                    ),
                },
            ],
            format=schema,
        )
        points = validate_points(response["message"]["content"], required, optional)
    except Exception as e:
        logger.warning("Using the fallback explanation: %s", e)
        points = required + optional

    return "\n".join(f"• {p}" for p in points)
