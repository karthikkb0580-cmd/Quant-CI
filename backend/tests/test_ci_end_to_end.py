import json
import os
import socket
import subprocess
import sys
import threading
import time

import uvicorn

from backend.tests.test_ci_client import ROOT
from backend.tests.test_repository_ownership import headers, register


def test_real_ci_client_ingests_and_learns_but_unknown_impact_keeps_full_suite(
    live, tmp_path
):
    client, _, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    owner = headers(tokens[0])
    policy = {
        "minimum_full_runs": 2,
        "minimum_observations": 2,
        "minimum_shadow_runs": 1,
        "minimum_shadow_recall": 1,
        "explore_underobserved": False,
    }
    assert client.patch(path, headers=owner, json={"policy": policy}).status_code == 200
    token = client.post(
        path + "/integrations", headers=owner, json={"name": "Real CI"}
    ).json()["token"]
    subprocess.run(
        ["git", "init", "-q"],
        cwd=tmp_path,
        capture_output=True,
        check=True,
        timeout=30,
    )

    python_path = os.pathsep.join(
        part
        for part in (
            str(ROOT),
            os.environ.get("PYTHONPATH", ""),
        )
        if part
    )
    tests = tmp_path / "test_service.py"
    tests.write_text(
        'import os\nimport time\ndef test_critical():\n    time.sleep(0.02)\n    assert "QUANTCI_API_TOKEN" not in os.environ\n    assert False, "PRIVATE_STACK_DETAIL"\ndef test_secondary():\n    time.sleep(2)\n    assert True\n',
        encoding="utf-8",
    )
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    address = f"http://127.0.0.1:{listener.getsockname()[1]}"
    server = uvicorn.Server(
        uvicorn.Config(client.app, log_level="error", lifespan="off")
    )
    thread = threading.Thread(
        target=server.run, kwargs={"sockets": [listener]}, daemon=True
    )
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not server.started and time.monotonic() < deadline:
            time.sleep(0.02)
        assert server.started
        for attempt in range(1, 23):
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "integrations.quantci_ci.client",
                    "--commit",
                    "abcdef1234567",
                    "--run-id",
                    f"real-ci-{attempt}",
                    "--budget",
                    "1",
                    "--allow-selective",
                    "--require-ingestion",
                    "--report",
                    str(tmp_path / "safe.xml"),
                    "--",
                    str(tests),
                    "--rootdir",
                    str(tmp_path),
                    "-q",
                ],
                cwd=tmp_path,
                env={
                    **os.environ,
                    "PYTHONPATH": python_path,
                    "QUANTCI_API_URL": address,
                    "QUANTCI_API_TOKEN": token,
                    "QUANTCI_REPOSITORY_ID": repository["id"],
                },
                capture_output=True,
                text=True,
                timeout=40,
                check=False,
            )
            assert result.returncode == 1, result.stdout + result.stderr
            assert "report processed" in result.stdout, result.stdout + result.stderr
            assert "PRIVATE_STACK_DETAIL" not in (tmp_path / "safe.xml").read_text()
            if attempt == 1:
                assert (
                    client.patch(
                        path + "/tests/critical",
                        headers=owner,
                        json={
                            "identifiers": ["test_service.py::test_critical"],
                            "critical": True,
                        },
                    ).status_code
                    == 204
                )
            if attempt == 2:
                evidence = client.get(path + "/analytics", headers=owner).json()
                assert evidence["evaluated_runs"] == 1, evidence
                assert evidence["failure_recall"] == 1
                assert (
                    client.patch(
                        path, headers=owner, json={"mode": "selective"}
                    ).status_code
                    == 409
                )
            if attempt == 21:
                evidence = client.get(path + "/analytics", headers=owner).json()
                assert evidence["observed_failures"] == 20
                assert (
                    client.patch(
                        path, headers=owner, json={"mode": "selective"}
                    ).status_code
                    == 200
                )
        history = client.get(path + "/runs", headers=owner).json()["items"]
        assert len(history) == 22
        assert history[0]["mode"] == "shadow"
        assert history[0]["expected_tests"] == 2
        assert history[1]["expected_tests"] == 2
        statistics = client.get(path + "/statistics", headers=owner).json()
        assert statistics["executions"] == 44
        assert statistics["failures"] == 22
        recommendation = client.get(path + "/optimizations", headers=owner).json()[
            "items"
        ][0]
        assert recommendation["execution_mode"] == "selective"
        assert recommendation["mandatory_tests"] == ["test_service.py::test_critical"]
        assert recommendation["estimated_duration"] <= 1
        (tmp_path / "summary.json").write_text(json.dumps(statistics))
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()
    assert not thread.is_alive()
