import json
from pathlib import Path

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--quantci-manifest")
    parser.addoption("--quantci-selection")


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    candidates = []
    for item in items:
        item.user_properties.append(("quantci.nodeid", item.nodeid))
        categories = [
            str(argument)
            for marker in item.iter_markers("quantci_category")
            for argument in marker.args
        ]
        candidates.append(
            {
                "canonical_id": item.nodeid,
                "file_path": item.path.relative_to(config.rootpath).as_posix(),
                "markers": sorted({marker.name for marker in item.iter_markers()}),
                "categories": categories,
            }
        )
    config._quantci_manifest = {
        "candidates": candidates,
        "executed_ids": [item.nodeid for item in items],
        "selective": False,
    }
    selection = config.getoption("--quantci-selection")
    if selection:
        data = json.loads(Path(selection).read_text(encoding="utf-8"))
        ids = data.get("execution_tests")
        available = {item.nodeid for item in items}
        supplied_candidates = {
            item["canonical_id"] for item in data.get("candidates", [])
        }
        if (
            data.get("execution_mode") == "selective"
            and data.get("feasible") is True
            and isinstance(ids, list)
            and ids
            and set(ids) <= available
            and available == supplied_candidates
            and set(data.get("mandatory_tests", [])) <= set(ids)
        ):
            selected = set(ids)
            deselected = [item for item in items if item.nodeid not in selected]
            items[:] = [item for item in items if item.nodeid in selected]
            config.hook.pytest_deselected(items=deselected)
            config._quantci_manifest.update(
                selective=True, executed_ids=[item.nodeid for item in items]
            )


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    output = session.config.getoption("--quantci-manifest")
    if output:
        manifest = getattr(
            session.config,
            "_quantci_manifest",
            {"candidates": [], "executed_ids": [], "selective": False},
        )
        manifest["complete"] = int(exitstatus) in (0, 1) and session.testsfailed >= 0
        Path(output).write_text(json.dumps(manifest), encoding="utf-8")
