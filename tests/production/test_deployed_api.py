import os

import httpx
import pytest

FRONTEND = os.getenv(
    "QUANTCI_FRONTEND_URL",
    "https://quant-ci-tawny.vercel.app",
)

BACKEND = os.getenv(
    "QUANTCI_BACKEND_URL",
    "https://quantci-api.onrender.com",
)

CANDIDATES = [
    {
        "test_id": "test_login",
        "risk_score": 0.9,
        "estimated_duration": 10,
    },
    {
        "test_id": "test_payment",
        "risk_score": 0.8,
        "estimated_duration": 20,
    },
    {
        "test_id": "test_database",
        "risk_score": 0.6,
        "estimated_duration": 15,
    },
    {
        "test_id": "test_profile",
        "risk_score": 0.2,
        "estimated_duration": 10,
    },
    {
        "test_id": "test_logout",
        "risk_score": 0.1,
        "estimated_duration": 5,
    },
]


@pytest.fixture(scope="module")
def client():
    with httpx.Client(timeout=90) as session:
        yield session


def test_deployment_revision(client):
    frontend = client.get(f"{FRONTEND}/build.json")
    backend = client.get(f"{BACKEND}/api/v1/health")

    assert frontend.status_code == 200
    assert backend.status_code == 200
    assert frontend.json()["revision"] == backend.json()["revision"]


def test_database_readiness(client):
    response = client.get(f"{FRONTEND}/api/v1/readiness")

    assert response.status_code == 200
    assert response.json()["database"] == "ready"


def test_proxy_consistency(client):
    payload = {
        "candidates": CANDIDATES,
        "budget_seconds": 30,
    }

    direct = client.post(
        f"{BACKEND}/api/optimization/select",
        json=payload,
    )

    proxy = client.post(
        f"{FRONTEND}/api/optimization/select",
        json=payload,
    )

    assert direct.status_code == 200
    assert proxy.status_code == 200
    assert direct.json() == proxy.json()


@pytest.mark.parametrize(
    "budget,count,duration",
    [
        (0, 0, 0),
        (1, 0, 0),
        (5, 1, 5),
        (10, 1, 10),
        (15, 2, 15),
        (30, 2, 30),
        (45, 3, 45),
        (60, 5, 60),
        (100, 5, 60),
    ],
)
def test_optimization(client, budget, count, duration):
    response = client.post(
        f"{FRONTEND}/api/optimization/select",
        json={
            "candidates": CANDIDATES,
            "budget_seconds": budget,
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["selected_count"] == count
    assert result["total_candidates"] == len(CANDIDATES)
    assert result["estimated_duration_seconds"] == duration
    assert result["estimated_duration_seconds"] <= budget
    assert len(result["selected_tests"]) == count
    assert len(set(result["selected_tests"])) == count

    selected = {
        item["test_id"]: item
        for item in CANDIDATES
        if item["test_id"] in result["selected_tests"]
    }

    assert len(selected) == count

    assert sum(item["estimated_duration"] for item in selected.values()) == duration

    expected = duration / budget if budget else 0

    assert result["budget_utilization"] == pytest.approx(expected)


@pytest.mark.parametrize(
    "candidates,budget",
    [
        ([], 30),
        (CANDIDATES, -1),
        ([{"test_id": "x", "risk_score": 1.5, "estimated_duration": 10}], 30),
        ([{"test_id": "x", "risk_score": -0.1, "estimated_duration": 10}], 30),
        ([{"test_id": "x", "risk_score": 0.5, "estimated_duration": 0}], 30),
        ([CANDIDATES[0], CANDIDATES[0]], 30),
    ],
)
def test_invalid_input(client, candidates, budget):
    response = client.post(
        f"{FRONTEND}/api/optimization/select",
        json={
            "candidates": candidates,
            "budget_seconds": budget,
        },
    )

    assert response.status_code == 422
