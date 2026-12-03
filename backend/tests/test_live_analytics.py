from uuid import uuid4

from backend.app.continuous.auth import utcnow
from backend.tests.test_live_ingestion import report
from backend.tests.test_live_selection import selection, setup_history
from backend.tests.test_repository_ownership import headers


def shadow_report(client, path, token, xml=None, **changes):
    recommendation = client.post(
        path + "/optimize", headers=headers(token), json=selection()
    ).json()
    now = utcnow().isoformat()
    payload = report(
        xml=xml
        or '<testsuite><testcase name="a" time="0.1"><failure/></testcase><testcase name="b" time="0.2"/></testsuite>',
        run_id=str(uuid4()),
        mode="shadow",
        optimization_id=recommendation["id"],
        started_at=now,
        completed_at=now,
        **changes,
    )
    response = client.post(path + "/reports", headers=headers(token), json=payload)
    assert response.status_code == 200, response.text
    return recommendation, payload


def test_shadow_evidence_gates_explicit_selective_mode(live):
    client, _, tokens = live
    token = tokens[0]
    path = setup_history(client, token)
    policy = {
        "minimum_full_runs": 2,
        "minimum_observations": 2,
        "minimum_shadow_runs": 1,
        "minimum_shadow_recall": 1,
        "explore_underobserved": False,
    }
    assert (
        client.patch(path, headers=headers(token), json={"policy": policy}).status_code
        == 200
    )
    assert (
        client.patch(
            path, headers=headers(token), json={"mode": "selective"}
        ).status_code
        == 409
    )
    shadow_report(client, path, token)
    evidence = client.get(path + "/analytics", headers=headers(token)).json()
    assert evidence["evaluated_runs"] == 1
    assert evidence["failure_recall"] == 1
    assert evidence["missed_failures"] == 0
    assert evidence["actual_ci_runtime_savings"] is None
    assert abs(evidence["items"][0]["estimated_runtime_reduction"] - 2 / 3) < 0.00001
    assert not client.get(path + "/readiness", headers=headers(token)).json()[
        "selective_ready"
    ]
    for _ in range(19):
        shadow_report(client, path, token)
    assert client.get(path + "/readiness", headers=headers(token)).json()[
        "selective_ready"
    ]
    assert (
        client.patch(
            path, headers=headers(token), json={"mode": "selective"}
        ).status_code
        == 200
    )
    recommendation = client.post(
        path + "/optimize", headers=headers(token), json=selection()
    ).json()
    assert recommendation["execution_mode"] == "selective"
    assert recommendation["execution_tests"] == ["junit:::a"]
    policy["full_suite_every"] = 1
    assert (
        client.patch(path, headers=headers(token), json={"policy": policy}).status_code
        == 200
    )
    periodic = client.post(
        path + "/optimize", headers=headers(token), json=selection()
    ).json()
    assert periodic["execution_mode"] == "full"
    assert "A periodic complete full-suite run is due" in periodic["warnings"]
    assert (
        client.get(path + "/analytics", headers=headers(tokens[1])).status_code == 404
    )


def test_no_failures_does_not_invent_recall(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    shadow_report(
        client,
        path,
        tokens[0],
        '<testsuite><testcase name="a" time="0.1"/><testcase name="b" time="0.2"/></testsuite>',
    )
    evidence = client.get(path + "/analytics", headers=headers(tokens[0])).json()
    assert evidence["evaluated_runs"] == 1
    assert evidence["failure_recall"] is None


def test_incomplete_outcomes_are_not_ground_truth(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    shadow_report(
        client,
        path,
        tokens[0],
        '<testsuite><testcase name="a" time="0.1"><failure/></testcase><testcase name="b"><skipped/></testcase></testsuite>',
    )
    evidence = client.get(path + "/analytics", headers=headers(tokens[0])).json()
    assert evidence["evaluated_runs"] == 0
    assert evidence["items"][0]["observed_failures"] is None


def test_foreign_and_retrospective_recommendations_are_rejected(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    other = setup_history(client, tokens[1])
    recommendation = client.post(
        path + "/optimize", headers=headers(tokens[0]), json=selection()
    ).json()
    for target, token in ((path, tokens[0]), (other, tokens[1])):
        payload = report(optimization_id=recommendation["id"])
        assert (
            client.post(
                target + "/reports", headers=headers(token), json=payload
            ).status_code
            == 422
        )
