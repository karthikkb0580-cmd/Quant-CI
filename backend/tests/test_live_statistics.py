from datetime import timedelta

import pytest

from backend.app.continuous.auth import utcnow
from backend.tests.test_live_ingestion import report
from backend.tests.test_repository_ownership import headers, register


def test_statistics_exclude_skipped_errors_and_future_available_data(live):
    client, _, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    cutoff = utcnow()
    for index, outcome in enumerate(("<failure/>", "", "<skipped/>", "<error/>")):
        payload = report(
            xml=f'<testsuite><testcase name="a" time="0.25">{outcome}</testcase></testsuite>',
            run_id=str(index),
            expected=1,
        )
        assert (
            client.post(
                path + "/reports", headers=headers(tokens[0]), json=payload
            ).status_code
            == 200
        )
    history = client.get(path + "/tests", headers=headers(tokens[0])).json()["items"][0]
    assert history["total_executions"] == 4
    assert history["eligible_executions"] == 2
    assert history["failure_probability"] == 0.5
    assert history["duration_observations"] == 2
    assert history["estimated_duration"] == 0.25
    assert history["limited_history"] is True
    assert (
        client.get(
            path + "/tests",
            headers=headers(tokens[0]),
            params={"as_of": cutoff.isoformat()},
        ).json()["items"]
        == []
    )
    assert (
        client.get(path + "/statistics", headers=headers(tokens[1])).status_code == 404
    )


def test_cold_start_and_missing_duration_are_conservative(live):
    client, _, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    assert (
        client.get(path + "/readiness", headers=headers(tokens[0])).json()["state"]
        == "collecting_data"
    )
    assert (
        client.post(
            path + "/reports", headers=headers(tokens[0]), json=report()
        ).status_code
        == 200
    )
    ready = client.get(path + "/readiness", headers=headers(tokens[0])).json()
    assert ready["state"] == "insufficient_history"
    assert ready["history"]["duration_coverage"] == 0.5
    assert ready["selective_ready"] is False
    rows = client.get(path + "/tests", headers=headers(tokens[0])).json()["items"]
    assert rows[0]["failure_probability"] == pytest.approx(2 / 3)
    assert rows[1]["estimated_duration"] is None
    assert (
        client.get(path + "/runs", headers=headers(tokens[0])).json()["items"][0][
            "complete"
        ]
        is True
    )


def test_stale_history_is_degraded(live):
    client, _, tokens = live
    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"
    old = utcnow() - timedelta(days=60)
    payload = report(
        started_at=(old - timedelta(seconds=1)).isoformat(),
        completed_at=old.isoformat(),
    )
    assert (
        client.post(
            path + "/reports", headers=headers(tokens[0]), json=payload
        ).status_code
        == 200
    )
    assert (
        client.get(path + "/readiness", headers=headers(tokens[0])).json()["state"]
        == "degraded_or_stale"
    )
