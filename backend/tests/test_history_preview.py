import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app

HEADER = "project,run_id,timestamp,commit_sha,changed_files_text,test_id,failed,duration_seconds\n"


def row(project="alpha", run="r1", test="a", failed="1", duration="0.005"):
    return f"{project},{run},2026-01-01T00:00:00Z,abcdef1,src/a.py,{test},{failed},{duration}\n"


@pytest.fixture
def client():
    with TestClient(create_app(Settings(environment="test"))) as value:
        yield value


def upload(client, content):
    return client.post(
        "/api/v1/history/preview-csv",
        content=content.encode("utf-8"),
        headers={"Content-Type": "text/csv"},
    )


def test_csv_preview_is_project_scoped_and_optimizable(client):
    response = upload(
        client,
        HEADER
        + row()
        + row(run="r2", failed="0", duration="0.015")
        + row(project="beta", test="foreign"),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["stored"] is False
    assert payload["execution_count"] == 3
    alpha = payload["projects"][0]
    assert alpha["name"] == "alpha"
    assert alpha["candidates"] == [
        {
            "test_id": "a",
            "risk_score": 0.5,
            "estimated_duration": 0.01,
            "historical_executions": 2,
        }
    ]
    result = client.post(
        "/api/optimization/select",
        json={"budget_seconds": 0.01, "candidates": alpha["candidates"]},
    )
    assert result.status_code == 200
    assert result.json()["selected_tests"] == ["a"]
    assert result.json()["estimated_duration_seconds"] <= 0.01


def test_missing_timing_uses_project_median(client):
    response = upload(client, HEADER + row() + row(test="b", duration=""))
    assert response.status_code == 200
    assert (
        response.json()["projects"][0]["candidates"][1]["estimated_duration"] == 0.005
    )


@pytest.mark.parametrize(
    "content",
    [
        HEADER,
        HEADER + row() * 2,
        HEADER + row(duration="nan"),
        HEADER + row(duration="-1"),
        HEADER + row(failed="true"),
        HEADER + row(duration="0"),
        "project,project\na,b\n",
        HEADER + row().replace("abcdef1", "not-a-sha"),
        HEADER + row().replace("00:00:00Z", "00:00:00"),
        HEADER + row().replace(",0.005", ""),
    ],
)
def test_invalid_csv_is_a_validation_error(client, content):
    response = upload(client, content)
    assert response.status_code == 422
    assert response.json()["detail"]


def test_rejects_wrong_content_type_and_oversize(client, monkeypatch):
    assert client.post("/api/v1/history/preview-csv", content="bad").status_code == 415
    monkeypatch.setattr("backend.app.api.history_preview.MAX_CSV_BYTES", 10)
    assert upload(client, HEADER + row()).status_code == 413


def test_invalid_utf8(client):
    response = client.post(
        "/api/v1/history/preview-csv",
        content=b"\xff",
        headers={"Content-Type": "text/csv"},
    )
    assert response.status_code == 422
