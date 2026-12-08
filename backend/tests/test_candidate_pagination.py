from backend.app.intelligence.candidate_pagination import paginate_candidates


def make_report(count=2833):
    return {
        "commit_sha": "abc123",
        "candidates": [f"test_{i}" for i in range(count)],
        "candidate_count": count,
        "candidates_truncated": False,
    }


def test_first_page():
    result = paginate_candidates(make_report(), 0, 100)
    assert len(result["items"]) == 100
    assert result["total"] == 2833
    assert result["has_more"] is True


def test_last_page():
    result = paginate_candidates(make_report(), 2800, 100)
    assert len(result["items"]) == 33
    assert result["has_more"] is False


def test_empty_page():
    result = paginate_candidates(make_report(), 3000, 100)
    assert result["items"] == []


def test_search():
    result = paginate_candidates(make_report(), search="TEST_2832")
    assert result["items"] == ["test_2832"]


def test_complete_report():
    result = paginate_candidates(make_report())
    assert result["complete"] is True


def test_incomplete_report():
    report = make_report()
    report["candidates"] = report["candidates"][:500]
    report["candidates_truncated"] = True

    result = paginate_candidates(report)

    assert result["complete"] is False
    assert result["stored_count"] == 500
    assert result["candidate_count"] == 2833


def test_static_candidates_are_unverified():
    result = paginate_candidates(make_report())
    assert result["execution_verified"] is False


def test_commit_identity():
    result = paginate_candidates(make_report())
    assert result["commit_sha"] == "abc123"
