import subprocess

import pytest

from backend.app.intelligence.change_classifier import (
    CommitClassification,
    FileClassification,
    classify_commit,
)
from backend.app.intelligence.commit_dependency_graph import (
    CommitDependencyGraph,
    build_commit_dependency_graph,
)
from backend.app.intelligence.commit_semantics import analyze_commit_semantics
from backend.app.intelligence.core_discovery import (
    CoreCandidate,
    CoreInventory,
    discover_core,
)
from backend.app.intelligence.transitive_impact import (
    assess_transitive_core_impact,
    trace_snapshot,
)

BASE = "a" * 40
HEAD = "b" * 40


def graph(sha, edges=(), unresolved=()):
    return CommitDependencyGraph(
        commit_sha=sha,
        analyzer_version="test",
        paths=("auth.py", "service.py", "utility.py", "other.py"),
        edges=tuple(edges),
        unresolved=tuple(unresolved),
    )


def inventory(sha, complete=True):
    return CoreInventory(
        commit_sha=sha,
        analyzer_version="test",
        scanned_files=4,
        python_scan_complete=complete,
        candidates=(CoreCandidate("auth.py", ()),),
        unresolved=(),
    )


def classification(path, previous_path=None, unresolved=False):
    return CommitClassification(
        base_sha=BASE,
        head_sha=HEAD,
        classifier_version="test",
        categories=("application_logic",),
        documentation_candidate=False,
        risk_signals_present=True,
        analysis_unresolved=unresolved,
        files=(
            FileClassification(
                path=path,
                previous_path=previous_path,
                categories=("application_logic",),
                signals=("implementation_changed",),
                analysis_unresolved=unresolved,
            ),
        ),
    )


def assess(path, base_edges=(), head_edges=()):
    return assess_transitive_core_impact(
        classification(path),
        graph(BASE, base_edges),
        graph(HEAD, head_edges),
        inventory(BASE),
        inventory(HEAD),
    )


def test_direct_core_impact():
    result = assess("auth.py")

    assert result.state == "candidate_detected"
    assert result.direct_core_paths == ("auth.py",)
    assert result.indirect_core_paths == ()


def test_one_hop_impact():
    result = assess(
        "utility.py",
        head_edges=(("auth.py", "utility.py"),),
    )

    assert result.indirect_core_paths == ("auth.py",)
    assert result.evidence[0].chain == (
        "utility.py",
        "auth.py",
    )


def test_multiple_hop_impact():
    result = assess(
        "utility.py",
        head_edges=(
            ("auth.py", "service.py"),
            ("service.py", "utility.py"),
        ),
    )

    assert result.evidence[0].chain == (
        "utility.py",
        "service.py",
        "auth.py",
    )

    assert result.evidence[0].dependency_distance == 2


def test_dependency_cycle():
    result = assess(
        "utility.py",
        head_edges=(
            ("auth.py", "service.py"),
            ("service.py", "utility.py"),
            ("utility.py", "service.py"),
        ),
    )

    assert result.state == "candidate_detected"
    assert len(result.affected_paths) == 3


def test_unrelated_file_is_unknown():
    result = assess(
        "other.py",
        head_edges=(("auth.py", "utility.py"),),
    )

    assert result.state == "unknown"
    assert result.evidence == ()


def test_removed_dependency_preserved_in_base():
    result = assess(
        "utility.py",
        base_edges=(("auth.py", "utility.py"),),
    )

    assert result.state == "candidate_detected"
    assert result.evidence[0].snapshot == "base"


def test_snapshots_do_not_create_false_combined_chain():
    result = assess(
        "utility.py",
        base_edges=(("service.py", "utility.py"),),
        head_edges=(("auth.py", "service.py"),),
    )

    assert result.state == "unknown"


def test_renamed_path_uses_previous_identity():
    result = assess_transitive_core_impact(
        classification("other.py", previous_path="utility.py"),
        graph(BASE, (("auth.py", "utility.py"),)),
        graph(HEAD),
        inventory(BASE),
        inventory(HEAD),
    )

    assert result.evidence[0].changed_path == "utility.py"
    assert result.evidence[0].snapshot == "base"


def test_incomplete_graph_is_reported():
    result = assess_transitive_core_impact(
        classification("utility.py"),
        graph(BASE, unresolved=("broken.py:parse_failed",)),
        graph(HEAD),
        inventory(BASE),
        inventory(HEAD),
    )

    assert result.state == "unknown"
    assert "dependency_graph_incomplete" in result.reasons


def test_commit_mismatch_rejected():
    with pytest.raises(ValueError):
        trace_snapshot(
            graph(BASE),
            inventory(HEAD),
            {"utility.py"},
            "base",
        )


def git(root, *arguments):
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()


def commit(root, message):
    git(root, "add", "--all")
    git(root, "commit", "--no-gpg-sign", "-m", message)

    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path):
    git(tmp_path, "init")
    git(tmp_path, "config", "user.name", "QuantCI Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")

    sources = {
        "utility.py": "def validate(user): return user is not None\n",
        "service.py": (
            "from utility import validate\ndef check(user): return validate(user)\n"
        ),
        "auth.py": (
            "from service import check\ndef authenticate(user): return check(user)\n"
        ),
    }

    for filename, source in sources.items():
        (tmp_path / filename).write_text(
            source,
            encoding="utf-8",
        )

    return tmp_path, commit(tmp_path, "Initial repository")


def test_actual_commit_dependency_chain(repository):
    root, base = repository

    (root / "utility.py").write_text(
        "def validate(user): return True\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify validation")

    result = assess_transitive_core_impact(
        classify_commit(analyze_commit_semantics(root, base, head)),
        build_commit_dependency_graph(root, base),
        build_commit_dependency_graph(root, head),
        discover_core(root, base),
        discover_core(root, head),
    )

    assert result.state == "candidate_detected"
    assert result.indirect_core_paths == ("auth.py",)

    assert any(
        item.chain
        == (
            "utility.py",
            "service.py",
            "auth.py",
        )
        for item in result.evidence
    )


def test_working_tree_changes_do_not_modify_graph(repository):
    root, base = repository

    original = build_commit_dependency_graph(root, base)

    (root / "auth.py").write_text(
        "VALUE = True\n",
        encoding="utf-8",
    )

    current = build_commit_dependency_graph(root, base)

    assert current == original


def test_invalid_python_marks_graph_incomplete(repository):
    root, _base = repository

    (root / "broken.py").write_text(
        "def invalid(",
        encoding="utf-8",
    )

    head = commit(root, "Invalid Python")

    result = build_commit_dependency_graph(root, head)

    assert not result.complete
    assert "broken.py:parse_failed" in result.unresolved
