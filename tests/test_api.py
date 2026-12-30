import json

import pytest
from fastapi.testclient import TestClient

from app import api, explanation_agent

client = TestClient(api.app)


def check(body, **params):
    return client.post("/check-eligibility", json=body, params=params)


def test_valid_application(payload):
    response = check(payload())
    assert response.status_code == 200
    body = response.json()
    assert body["verdict"] == "APPROVED"
    assert body["explanation"] is None
    assert len(body["decision_trace"]) == 6


def test_explanation_is_returned_when_ollama_is_offline(payload, monkeypatch):
    def offline(**kwargs):
        raise ConnectionError

    monkeypatch.setattr(explanation_agent.ollama, "chat", offline)
    response = check(payload(kyc_verified=False), explain=True)
    assert response.status_code == 200
    assert "REJECTED" in response.json()["explanation"]


@pytest.mark.parametrize(
    "field, value",
    [
        ("credit_score", 99999),
        ("credit_score", 299),
        ("total_monthly_emi", -1),
        ("annual_income", -1),
        ("monthly_income", -1),
        ("age", -5),
        ("age", 121),
        ("annual_income", "NaN"),
        ("annual_income", "Infinity"),
    ],
)
def test_impossible_inputs_are_refused(payload, field, value):
    response = check(payload(**{field: value}))
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_raw_nan_and_infinity_are_refused(payload, value):
    # json.dumps writes these as bare NaN and Infinity, which the server parses.
    body = json.dumps(payload(annual_income=value))
    response = client.post("/check-eligibility", content=body)
    assert response.status_code == 422


def test_system_errors_return_500_without_internal_details(payload, monkeypatch):
    def broken():
        raise RuntimeError("secret detail")

    monkeypatch.setattr(api, "build_fast_graph", broken)
    response = check(payload())
    assert response.status_code == 500
    assert "secret detail" not in response.text
