from backend.app.intelligence.test_impact import analyze_test_impact
from backend.app.intelligence.dependency_graph import build_dependency_graph


def test_src_layout_import_resolution(tmp_path):
    source = tmp_path / "src" / "click"
    source.mkdir(parents=True)

    (source / "__init__.py").write_text("", encoding="utf-8")
    (source / "core.py").write_text("VALUE = 1", encoding="utf-8")

    tests = tmp_path / "tests"
    tests.mkdir()

    (tests / "test_core.py").write_text(
        "from click.core import VALUE\n"
        "def test_value(): assert VALUE == 1\n",
        encoding="utf-8",
    )

    result = analyze_test_impact(
        tmp_path,
        ["src/click/core.py"],
    )

    assert result["selected_test_files"] == 1
    assert result["conservative_fallback"] is False


def test_zero_selection_triggers_fallback(tmp_path):
    (tmp_path / "core.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    (tmp_path / "test_other.py").write_text(
        "def test_other(): assert True",
        encoding="utf-8",
    )

    result = analyze_test_impact(
        tmp_path,
        ["core.py"],
    )

    assert result["conservative_fallback"] is True
    assert result["selected_test_files"] == 1


def test_graph_and_impact_share_imports(tmp_path):
    (tmp_path / "core.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    (tmp_path / "test_core.py").write_text(
        "from core import VALUE",
        encoding="utf-8",
    )

    graph = build_dependency_graph(tmp_path)
    impact = analyze_test_impact(tmp_path, ["core.py"])

    assert graph["edge_count"] == 1
    assert impact["selected_test_files"] == 1
