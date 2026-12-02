import json
import os
import time
from pathlib import Path

from backend.tests.test_live_ingestion import report
from backend.tests.test_repository_ownership import headers, register


def test_bulk_ingestion_duplicate_and_selection(live):
    client, _, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    auth = headers(tokens[0])
    xml = (
        "<testsuite>"
        + "".join(
            f'<testcase name="test_{index}" time="0.1">'
            + ("<failure/>" if index % 10 == 0 else "")
            + "</testcase>"
            for index in range(1000)
        )
        + "</testsuite>"
    )
    payload = report(xml=xml, expected=1000)
    measurements = {}
    started = time.perf_counter()
    ingested = client.post(path + "/reports", headers=auth, json=payload)
    measurements["ingestion_seconds"] = time.perf_counter() - started
    assert ingested.status_code == 200, ingested.text
    assert ingested.json()["inserted_executions"] == 1000
    started = time.perf_counter()
    duplicate = client.post(path + "/reports", headers=auth, json=payload)
    measurements["duplicate_seconds"] = time.perf_counter() - started
    assert duplicate.json()["inserted_executions"] == 0
    assert (
        client.patch(
            path, headers=auth, json={"policy": {"explore_underobserved": False}}
        ).status_code
        == 200
    )
    started = time.perf_counter()
    selected = client.post(
        path + "/optimize",
        headers=auth,
        json={
            "commit_sha": "abcdef1234567",
            "budget_seconds": 10,
            "discovery_complete": True,
            "candidates": [
                {"canonical_id": f"junit:::test_{index}"} for index in range(1000)
            ],
        },
    )
    measurements["selection_seconds"] = time.perf_counter() - started
    assert selected.status_code == 200, selected.text
    assert selected.json()["estimated_duration"] <= 10
    assert selected.json()["selected_count"] == 100
    started = time.perf_counter()
    statistics = client.get(path + "/statistics", headers=auth)
    measurements["statistics_seconds"] = time.perf_counter() - started
    assert statistics.json()["executions"] == 1000
    assert statistics.json()["failures"] == 100
    if output := os.getenv("QUANTCI_PERFORMANCE_OUTPUT"):
        destination = Path(output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(
                {
                    "tests": 1000,
                    "reports": 1,
                    "concurrent_clients": 1,
                    "transport": "FastAPI TestClient with PostgreSQL Docker on this Windows host",
                    "measurements": measurements,
                    "limitations": "One cold sample; no throughput, WAN, sustained load, or production latency claims",
                },
                indent=2,
            ),
            encoding="utf-8",
        )
