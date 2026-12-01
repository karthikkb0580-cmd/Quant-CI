import math

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.history.optimizer import TestCandidate, optimize_tests
from backend.app.main import create_app


def test_factory_includes_optimizer_routes():
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.post(
            "/api/optimization/select",
            json={
                "budget_seconds": 0.005,
                "candidates": [
                    {
                        "test_id": " tiny ",
                        "risk_score": 0.8,
                        "estimated_duration": 0.005,
                    }
                ],
            },
        )
    assert response.status_code == 200
    assert response.json()["selected_tests"] == ["tiny"]
    assert response.json()["estimated_duration_seconds"] == 0.005


def test_budget_has_no_extra_tolerance():
    result = optimize_tests(
        [TestCandidate("too-long", 1, math.nextafter(0.1, math.inf))], 0.1
    )
    assert result["selected_count"] == 0
    assert result["estimated_duration_seconds"] <= 0.1


def test_zero_budget_cannot_select_subnormal_duration():
    assert (
        optimize_tests([TestCandidate("tiny", 1, math.ulp(0.0))], 0)["selected_count"]
        == 0
    )


@pytest.mark.parametrize("value", [math.inf, -math.inf, math.nan])
def test_optimizer_rejects_nonfinite_numbers(value):
    with pytest.raises(ValueError):
        optimize_tests([], value)
    with pytest.raises(ValueError):
        optimize_tests([TestCandidate("test", 1, value)], 1)
    with pytest.raises(ValueError):
        optimize_tests([TestCandidate("test", value, 1)], 1)


def test_nonfinite_request_returns_json_validation_error():
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.post(
            "/api/optimization/select",
            content='{"budget_seconds": Infinity, "candidates": [{"test_id": "a", "risk_score": 1, "estimated_duration": 1}]}',
            headers={"Content-Type": "application/json"},
        )
    assert response.status_code == 422
    assert "detail" in response.json()


def test_whitespace_duplicate_identifiers_rejected():
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.post(
            "/api/optimization/select",
            json={
                "budget_seconds": 2,
                "candidates": [
                    {"test_id": name, "risk_score": 1, "estimated_duration": 1}
                    for name in ("a", " a ")
                ],
            },
        )
    assert response.status_code == 422


def test_unexpected_error_is_sanitized_and_has_request_id():
    app = create_app(Settings(environment="test"))

    @app.get("/test-error")
    def error_route():
        raise RuntimeError("private connection details")

    with TestClient(app) as client:
        response = client.get("/test-error")
    assert response.status_code == 500
    assert response.json() == {"detail": "An unexpected error occurred"}
    assert len(response.headers["X-Request-ID"]) == 32


def test_cors_only_allows_configured_origin():
    app = create_app(
        Settings(environment="test", cors_origins=("https://quantci.example",))
    )
    with TestClient(app) as client:
        allowed = client.options(
            "/api/optimization/select",
            headers={
                "Origin": "https://quantci.example",
                "Access-Control-Request-Method": "POST",
            },
        )
        blocked = client.options(
            "/api/optimization/select",
            headers={
                "Origin": "https://other.example",
                "Access-Control-Request-Method": "POST",
            },
        )
    assert allowed.status_code == 200
    assert allowed.headers["Access-Control-Allow-Origin"] == "https://quantci.example"
    assert blocked.status_code == 400
