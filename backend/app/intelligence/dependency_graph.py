from pathlib import Path

from backend.app.intelligence.module_graph import build_module_graph


def build_dependency_graph(root):
    root = Path(root).resolve()
    graph = build_module_graph(root)

    nodes = [
        {
            "id": module,
            "path": relative,
            "is_test": (
                Path(relative).name.startswith("test_")
                or Path(relative).name.endswith("_test.py")
            ),
        }
        for module, relative in sorted(
            graph["module_to_path"].items()
        )
    ]

    edges = [
        {
            "source": module,
            "target": dependency,
            "relationship": "imports",
        }
        for module, dependencies in sorted(
            graph["dependencies"].items()
        )
        for dependency in sorted(dependencies)
    ]

    return {
        "analysis_type": "static_dependency_graph",
        "execution_performed": False,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
        "skipped_files": graph["skipped"],
        "source_roots": graph["source_roots"],
        "limitations": [
            "Dynamic imports are not resolved",
            "Module resolution is approximate",
            "Third-party dependencies are excluded",
            "Static imports do not prove runtime relationships",
        ],
    }
