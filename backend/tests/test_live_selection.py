from backend.tests.test_live_ingestion import report
from backend.tests.test_repository_ownership import headers, register


def selection(candidates=None, budget=0.1):
    return {
        "commit_sha": "abcdef1234567",
        "budget_seconds": budget,
        "discovery_complete": True,
        "candidates": candidates
        or [{"canonical_id": "junit:::a"}, {"canonical_id": "junit:::b"}],
    }


def setup_history(client, token):
    repository = register(client, token)
    path = f"/api/v1/repositories/{repository['id']}"
    payload = report(
        xml='<testsuite><testcase name="a" time="0.1"><failure/></testcase><testcase name="b" time="0.2"/></testsuite>'
    )
    assert (
        client.post(path + "/reports", headers=headers(token), json=payload).status_code
        == 200
    )
    assert (
        client.patch(
            path,
            headers=headers(token),
            json={"policy": {"explore_underobserved": False}},
        ).status_code
        == 200
    )
    return path


def test_shadow_selection_respects_budget_and_is_saved(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    response = client.post(
        path + "/optimize", headers=headers(tokens[0]), json=selection()
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "feasible"
    assert result["selected_tests"] == ["junit:::a"]
    assert result["estimated_duration"] <= 0.1
    assert result["operating_mode"] == "shadow"
    assert result["execution_mode"] == "full"
    assert result["execution_tests"] == ["junit:::a", "junit:::b"]
    assert (
        client.get(path + "/optimizations", headers=headers(tokens[0])).json()["items"][
            0
        ]
        == result
    )
    assert (
        client.post(
            path + "/optimize", headers=headers(tokens[1]), json=selection()
        ).status_code
        == 404
    )


def test_mandatory_over_budget_is_explicitly_infeasible(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    assert (
        client.patch(
            path + "/tests/critical",
            headers=headers(tokens[0]),
            json={"identifiers": ["junit:::b"], "critical": True},
        ).status_code
        == 204
    )
    result = client.post(
        path + "/optimize", headers=headers(tokens[0]), json=selection()
    ).json()
    assert result["status"] == "budget_infeasible"
    assert result["feasible"] is False
    assert result["mandatory_tests"] == ["junit:::b"]
    assert "junit:::b" in result["selected_tests"]
    assert result["execution_mode"] == "full"


def test_missing_mandatory_and_unknown_duration_fall_back(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    assert (
        client.patch(
            path,
            headers=headers(tokens[0]),
            json={"policy": {"mandatory_test_ids": ["not_discovered"]}},
        ).status_code
        == 200
    )
    result = client.post(
        path + "/optimize", headers=headers(tokens[0]), json=selection()
    ).json()
    assert result["status"] == "unresolved_mandatory"
    assert "not_discovered" in result["mandatory_tests"]
    assert (
        client.patch(
            path,
            headers=headers(tokens[0]),
            json={"policy": {"mandatory_test_ids": []}},
        ).status_code
        == 200
    )
    result = client.post(
        path + "/optimize",
        headers=headers(tokens[0]),
        json=selection([{"canonical_id": "new"}]),
    ).json()
    assert result["status"] == "unknown_duration"
    assert result["candidates"][0]["failure_probability"] == 0.5
    assert result["estimated_duration"] is None
    assert result["execution_mode"] == "full"


def test_marker_and_modified_test_policies(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    client.patch(
        path,
        headers=headers(tokens[0]),
        json={
            "policy": {
                "mandatory_markers": ["security"],
                "explore_underobserved": False,
            }
        },
    )
    result = client.post(
        path + "/optimize",
        headers=headers(tokens[0]),
        json=selection(
            [
                {"canonical_id": "junit:::a", "markers": ["security"]},
                {"canonical_id": "junit:::b", "changed": True},
            ],
            budget=0.3,
        ),
    ).json()
    assert result["feasible"] is True
    assert set(result["mandatory_tests"]) == {"junit:::a", "junit:::b"}
    assert result["estimated_duration"] <= 0.3


def test_other_repository_history_does_not_supply_new_test_estimates(live):
    client, _, tokens = live
    setup_history(client, tokens[0])
    other = register(client, tokens[1])
    path = f"/api/v1/repositories/{other['id']}"
    result = client.post(
        path + "/optimize", headers=headers(tokens[1]), json=selection()
    ).json()
    assert result["status"] == "unknown_duration"
    assert all(item["eligible_executions"] == 0 for item in result["candidates"])


def test_invalid_changed_paths_are_validation_errors(live):
    client, _, tokens = live
    path = setup_history(client, tokens[0])
    payload = selection()
    payload["changed_files"] = ["../outside.py"]
    assert (
        client.post(
            path + "/optimize", headers=headers(tokens[0]), json=payload
        ).status_code
        == 422
    )
    payload = selection([{"canonical_id": "test", "file_path": "C:/outside.py"}])
    assert (
        client.post(
            path + "/optimize", headers=headers(tokens[0]), json=payload
        ).status_code
        == 422
    )
