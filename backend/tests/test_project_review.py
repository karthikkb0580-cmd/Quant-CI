import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.intelligence.project_review import review_project
from backend.app.main import create_app
from backend.app.uploads.storage import UploadStore


@pytest.fixture
def client(tmp_path):
    app = create_app(Settings(environment="test"))
    app.state.upload_store = UploadStore(tmp_path / "uploads")
    with TestClient(app) as test_client:
        yield test_client


def upload(client, source=b"pass", name="model.py"):
    response = client.post(
        "/api/v1/intelligence/source-file", content=source, headers={"X-Filename": name}
    )
    assert response.status_code == 201, response.text
    return response.json()


def review(client, created, payload=None, token=True):
    return client.post(
        f"/api/v1/intelligence/uploads/{created['upload_id']}/review",
        json=payload or {},
        headers={"X-Upload-Token": created["access_token"]} if token else {},
    )


def test_file_review_identifies_evidence_without_execution(client, tmp_path):
    marker = tmp_path / "must-not-exist"
    source = f"""from sklearn.ensemble import RandomForestClassifier as Forest
import pickle
from pathlib import Path
Path({str(marker)!r}).write_text("executed")
api_key = "private-credential-do-not-echo"
model = Forest()
model.fit(X_train, y_train)
pickle.load(open("weights.pkl", "rb"))
"""
    report = review(client, upload(client, source.encode())).json()
    assert report["models"][0]["name"] == "RandomForestClassifier"
    assert report["models"][0]["line"] == 6
    assert report["models"][0]["task"] == "classification"
    codes = {item["code"] for item in report["findings"]}
    assert {
        "embedded_credential",
        "unsafe_execution_or_loading",
        "split_not_found",
        "evaluation_not_found",
    } <= codes
    assert "private-credential-do-not-echo" not in json.dumps(report)
    assert report["execution_performed"] is False
    assert report["safety"]["certified_safe"] is False
    assert report["safety"]["status"] == "needs_review"
    assert not marker.exists()
    assert report["budget"]["scheduled_checks"] == 0


def test_syntax_error_remains_high_priority(client):
    report = review(client, upload(client, b"def broken(:\n")).json()
    assert report["safety"]["status"] == "needs_review"
    assert report["findings"][0]["certainty"] == "confirmed"
    assert report["findings"][0]["line"] == 1


def test_notebook_imports_cross_cells_and_outputs_stay_private(client):
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "source": ["from sklearn.linear_model import Ridge\n"],
            },
            {
                "cell_type": "code",
                "source": "model = Ridge()",
                "outputs": [{"text": "PRIVATE OUTPUT"}],
            },
            {"cell_type": "code", "source": "%pip install something"},
        ]
    }
    report = review(
        client, upload(client, json.dumps(notebook).encode(), "model.ipynb")
    ).json()
    assert report["models"][0]["name"] == "Ridge"
    assert report["models"][0]["path"] == "model.ipynb#cell-2"
    assert "PRIVATE OUTPUT" not in json.dumps(report)
    assert len(report["coverage"]["skipped"]) == 1


def test_model_checkpoint_constructor_and_pipeline_keyword(client):
    source = b"""from transformers import AutoModelForCausalLM, pipeline
model = AutoModelForCausalLM.from_pretrained("example")
classifier = pipeline(task="text-classification")
"""
    report = review(client, upload(client, source)).json()
    assert [model["task"] for model in report["models"]] == [
        "text generation",
        "text-classification",
    ]


def test_non_ml_source_does_not_invent_model(client):
    report = review(client, upload(client, b"def hello(): return 1")).json()
    assert report["models"] == []
    assert "training" not in {item["stage"] for item in report["test_plan"]}
    assert report["safety"]["certified_safe"] is False


def test_zip_review_discovers_each_test_in_stage_order(client):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "model.py",
            "from sklearn.ensemble import RandomForestClassifier\nmodel = RandomForestClassifier()",
        )
        archive.writestr(
            "test_model.py",
            "def test_latency(): pass\ndef test_split(): pass\ndef test_predict(): pass\n",
        )
        archive.writestr("weights.pkl", b"not safe to deserialize")
    response = client.post(
        "/api/v1/uploads",
        content=buffer.getvalue(),
        headers={"Content-Type": "application/zip"},
    )
    assert response.status_code == 201
    report = review(client, response.json()).json()
    cases = [item for item in report["test_plan"] if item["kind"] == "existing_test"]
    assert [item["title"] for item in cases] == [
        "test_model.py::test_split",
        "test_model.py::test_predict",
        "test_model.py::test_latency",
    ]
    assert all(item["test_status"] == "not_run" for item in cases)
    assert report["artifacts"][0]["inspection"].startswith("Inventory only")


def test_budget_preserves_order_exact_decimal_and_unknowns(client):
    created = upload(client)
    plan = review(client, created).json()["test_plan"]
    estimates = {
        item["id"]: duration
        for item, duration in zip(plan, [0.1, 0.2, 0.3, 0.01, 0.02], strict=True)
    }
    report = review(
        client, created, {"budget_seconds": 0.3, "estimates": estimates}
    ).json()
    assert report["budget"]["scheduled_seconds"] == 0.3
    assert report["budget"]["scheduled_checks"] == 2
    assert report["budget"]["remaining_seconds"] == 0
    assert [item["budget_status"] for item in report["test_plan"]] == [
        "scheduled",
        "scheduled",
        "deferred_by_budget",
        "blocked_by_earlier_check",
        "blocked_by_earlier_check",
    ]
    del estimates[plan[0]["id"]]
    report = review(
        client, created, {"budget_seconds": 60, "estimates": estimates}
    ).json()
    assert report["budget"]["scheduled_checks"] == 0
    assert report["test_plan"][1]["budget_status"] == "blocked_by_earlier_check"


@pytest.mark.parametrize(
    "payload",
    [
        {"budget_seconds": -1},
        {"budget_seconds": 604801},
        {"estimates": {"recommended:source": 0}},
        {"estimates": {"recommended:source": "NaN"}},
        {"estimates": {"not-a-test": 1}},
        {"unknown": 1},
    ],
)
def test_invalid_budget_rejected(client, payload):
    assert review(client, upload(client), payload).status_code == 422


def test_token_required_and_expired_session_rejected(client):
    created = upload(client)
    assert review(client, created, token=False).status_code == 404
    store = client.app.state.upload_store
    metadata = store.get(created["upload_id"], created["access_token"])
    metadata["expires_at"] = 0
    store.save_metadata(created["upload_id"], metadata)
    assert review(client, created).status_code == 404


@pytest.mark.parametrize(
    "name",
    [
        "../model.py",
        "C:\\model.py",
        "model.exe",
        "model.py/evil.py",
        "CON.py",
        "NUL.ipynb",
    ],
)
def test_unsafe_source_filename_rejected(client, name):
    assert (
        client.post(
            "/api/v1/intelligence/source-file",
            content=b"pass",
            headers={"X-Filename": name},
        ).status_code
        == 422
    )


def test_source_upload_limits(client):
    assert (
        client.post(
            "/api/v1/intelligence/source-file",
            content=b"",
            headers={"X-Filename": "model.py"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/intelligence/source-file",
            content=b"x" * 2_000_001,
            headers={"X-Filename": "model.py"},
        ).status_code
        == 413
    )


def test_github_import_can_be_reviewed(client, monkeypatch):
    def clone(url, destination):
        destination.mkdir()
        (destination / "model.py").write_text(
            "from sklearn.cluster import KMeans\nmodel = KMeans()"
        )
        return {"url": url, "commit": "a" * 40}

    monkeypatch.setattr("backend.app.api.intelligence.clone_public_repository", clone)
    created = client.post(
        "/api/v1/intelligence/github",
        json={"url": "https://github.com/example/project"},
    )
    assert created.status_code == 201
    assert review(client, created.json()).json()["models"][0]["task"] == "clustering"


def test_unsupported_language_reports_scope(tmp_path):
    (tmp_path / "model.js").write_text("const model = train();")
    result = review_project(tmp_path)
    assert result["safety"]["status"] == "insufficient_evidence"
    assert result["models"] == []
