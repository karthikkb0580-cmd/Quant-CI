from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from sqlalchemy import func, select

from backend.app.continuous.auth import utcnow
from backend.app.continuous.tables import executions, receipts, runs, test_cases
from backend.tests.test_repository_ownership import headers, register


def report(xml=None, run_id="1", report_id="junit.xml", expected=2, **run_changes):
    now = utcnow() - timedelta(minutes=1)
    return {
        "report_id": report_id,
        "run": {
            "external_id": run_id,
            "job": "python-3.14",
            "commit_sha": "abcdef1234567",
            "branch": "main",
            "started_at": (now - timedelta(seconds=10)).isoformat(),
            "completed_at": now.isoformat(),
            "exit_code": 1,
            "expected_tests": expected,
            **run_changes,
        },
        "xml": xml
        or '<testsuite><testcase classname="tests.app" name="test_a" time="0.1"><failure message="SECRET"/></testcase><testcase classname="tests.app" name="test_b"/></testsuite>',
    }


def test_ingestion_is_transactional_idempotent_and_private(live):
    client, engine, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    credential = client.post(
        path + "/integrations",
        headers=headers(tokens[0]),
        json={"name": "CI", "scopes": ["reports"]},
    ).json()["token"]
    payload = report()
    first = client.post(path + "/reports", headers=headers(credential), json=payload)
    assert first.status_code == 200, first.text
    assert first.json()["inserted_executions"] == 2
    assert first.json()["run_complete"] is True
    assert (
        client.post(
            path + "/reports", headers=headers(credential), json=payload
        ).json()["status"]
        == "duplicate"
    )
    assert (
        client.post(
            path + "/reports", headers=headers(tokens[1]), json=payload
        ).status_code
        == 404
    )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(executions)) == 2
        assert connection.scalar(select(func.count()).select_from(receipts)) == 1
        assert connection.scalar(select(func.count()).select_from(test_cases)) == 2
        assert (
            connection.execute(
                select(executions.c.duration_seconds).where(
                    executions.c.status == "passed"
                )
            ).scalar_one()
            is None
        )
    conflict = {**payload, "xml": payload["xml"].replace('time="0.1"', 'time="0.2"')}
    assert (
        client.post(
            path + "/reports", headers=headers(credential), json=conflict
        ).status_code
        == 409
    )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(receipts)) == 1


def test_run_attempts_and_matrix_jobs_are_independent(live):
    client, engine, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}/reports"
    for changes in ({}, {"workflow_attempt": 2}, {"job": "python-3.13"}):
        assert (
            client.post(
                path, headers=headers(tokens[0]), json=report(**changes)
            ).status_code
            == 200
        )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(runs)) == 3
        assert connection.scalar(select(func.count()).select_from(executions)) == 6


def test_multiple_reports_complete_one_run_and_retry_records(live):
    client, engine, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}/reports"
    payload = report(
        xml='<testsuite><testcase name="a" time="0.1"/></testsuite>', report_id="part-a"
    )
    assert (
        client.post(path, headers=headers(tokens[0]), json=payload).json()[
            "run_complete"
        ]
        is False
    )
    second = {
        **payload,
        "report_id": "part-b",
        "xml": '<testsuite><testcase name="b" time="0.1"/></testsuite>',
    }
    assert (
        client.post(path, headers=headers(tokens[0]), json=second).json()[
            "run_complete"
        ]
        is True
    )
    retry = {
        **payload,
        "report_id": "retry",
        "test_attempt": 2,
        "xml": '<testsuite><testcase name="a" time="0.2"/></testsuite>',
    }
    assert (
        client.post(path, headers=headers(tokens[0]), json=retry).json()[
            "inserted_executions"
        ]
        == 1
    )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(executions)) == 3


def test_incomplete_and_oversized_reports(live):
    client, engine, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}/reports"
    assert (
        client.post(path, headers=headers(tokens[0]), json=report(exit_code=2)).json()[
            "run_complete"
        ]
        is False
    )
    assert (
        client.post(
            path, headers=headers(tokens[0]), json=report(run_id="2", expected=1)
        ).status_code
        == 422
    )
    assert (
        client.post(
            path,
            headers=headers(tokens[0]),
            json=report(run_id="3", xml="<!DOCTYPE x><testsuite/>"),
        ).status_code
        == 422
    )
    assert (
        client.post(
            path, headers=headers(tokens[0]), content=b"x" * 8000001
        ).status_code
        == 413
    )
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(runs)) == 1


def test_concurrent_duplicate_submission_inserts_once(live):
    client, engine, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}/reports"
    payload = report()
    with ThreadPoolExecutor(max_workers=2) as workers:
        replies = list(
            workers.map(
                lambda _: client.post(path, headers=headers(tokens[0]), json=payload),
                range(2),
            )
        )
    assert all(reply.status_code == 200 for reply in replies)
    assert sorted(reply.json()["status"] for reply in replies) == [
        "duplicate",
        "processed",
    ]
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(executions)) == 2
