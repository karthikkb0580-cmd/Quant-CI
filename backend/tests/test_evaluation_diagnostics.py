from backend.tests.test_live_analytics import shadow_report
from backend.tests.test_live_selection import setup_history
from backend.tests.test_repository_ownership import headers, register


def test_empty_readiness_explains_missing_evidence(live):
    client, _, tokens = live

    repository = register(client, tokens[0])
    path = f"/api/v1/repositories/{repository['id']}"

    result = client.get(
        path + "/readiness",
        headers=headers(tokens[0]),
    )

    assert result.status_code == 200

    data = result.json()

    assert data["state"] == "collecting_data"
    assert data["selective_ready"] is False
    assert len(data["reasons"]) >= 5


def test_shadow_explains_skipped_outcomes(live):
    client, _, tokens = live

    path = setup_history(client, tokens[0])

    shadow_report(
        client,
        path,
        tokens[0],
        '<testsuite><testcase name="a" time="0.1"><failure/></testcase><testcase name="b"><skipped/></testcase></testsuite>',
    )

    result = client.get(
        path + "/analytics",
        headers=headers(tokens[0]),
    )

    assert result.status_code == 200

    data = result.json()

    assert data["linked_runs"] == 1
    assert data["evaluated_runs"] == 0
    assert data["failure_recall"] is None
    assert "skipped" in data["items"][0]["limitation"]


def test_valid_shadow_evidence_is_retained(live):
    client, _, tokens = live

    path = setup_history(client, tokens[0])

    shadow_report(client, path, tokens[0])

    result = client.get(
        path + "/analytics",
        headers=headers(tokens[0]),
    )

    assert result.status_code == 200

    data = result.json()

    assert data["evaluated_runs"] == 1
    assert data["failure_recall"] == 1
    assert data["actual_ci_runtime_savings"] is None
    assert data["items"][0]["limitation"] is None
