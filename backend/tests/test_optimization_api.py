from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_optimization_endpoint():
    response = client.post(
        "/api/optimization/select",
        json={
            "budget_seconds": 10,
            "candidates": [
                {
                    "test_id": "test_a",
                    "risk_score": 0.9,
                    "estimated_duration": 5,
                },
                {
                    "test_id": "test_b",
                    "risk_score": 0.2,
                    "estimated_duration": 5,
                },
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["selected_tests"] == ["test_a", "test_b"]


def test_optimization_rejects_duplicates():
    response = client.post(
        "/api/optimization/select",
        json={
            "budget_seconds": 10,
            "candidates": [
                {
                    "test_id": "test_a",
                    "risk_score": 0.9,
                    "estimated_duration": 5,
                },
                {
                    "test_id": "test_a",
                    "risk_score": 0.2,
                    "estimated_duration": 5,
                },
            ],
        },
    )

    assert response.status_code == 422


def test_optimization_rejects_invalid_risk():
    response = client.post(
        "/api/optimization/select",
        json={
            "budget_seconds": 10,
            "candidates": [
                {
                    "test_id": "test_a",
                    "risk_score": 1.5,
                    "estimated_duration": 5,
                }
            ],
        },
    )

    assert response.status_code == 422
