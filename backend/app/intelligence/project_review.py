from collections import Counter
from pathlib import Path

from backend.app.intelligence.detector import analyze_project
from backend.app.intelligence.ml_review import finding, review_ml_sources
from backend.app.intelligence.model_validation import validation_focus
from backend.app.intelligence.static_analysis import (
    _walk_project,
    analyze_repository_static,
)
from backend.app.intelligence.test_discovery import discover_tests
from backend.app.intelligence.test_plan import apply_budget, build_test_plan


def review_project(root, budget_seconds=60, estimates=None):
    root = Path(root).resolve()
    files = list(_walk_project(root))
    ml = review_ml_sources(root, files)
    for model in ml["models"]:
        model["recommended_validation"] = validation_focus(model["task"])
    static = analyze_repository_static(root)
    discovery = discover_tests(root)
    summary = analyze_project(root)
    is_ml = bool(
        ml["models"]
        or ml["artifacts"]
        or any(item["kind"] == "ml_import" for item in ml["signals"])
    )
    kinds = {item["kind"] for item in ml["signals"]}
    findings = ml["findings"]
    if not discovery["test_files"]:
        findings.append(
            finding(
                "no_tests",
                "medium",
                "No supported test files were discovered. Recommended checks below need to be written or performed manually.",
            )
        )
    if is_ml and "training" in kinds and "split" not in kinds:
        findings.append(
            finding(
                "split_not_found",
                "medium",
                "Training calls were found without a recognized split API. Verify external datasets and time/group isolation; absence of a recognized call is not proof of leakage.",
            )
        )
    if is_ml and "evaluation" not in kinds:
        findings.append(
            finding(
                "evaluation_not_found",
                "medium",
                "No supported evaluation calls were recognized. Model quality and suitability need held-out metrics and an acceptance threshold.",
            )
        )
    if is_ml and "training" in kinds and "seed" not in kinds:
        findings.append(
            finding(
                "seed_not_found",
                "low",
                "No recognized seed configuration was found. Check reproducibility settings before comparing model runs.",
            )
        )
    for item in static["files"]:
        if item.get("risk_level") == "high":
            findings.append(
                finding(
                    "complex_source",
                    "medium",
                    "High static complexity score: prioritize focused tests for this file.",
                    item["path"],
                )
            )
    severities = Counter(item["severity"] for item in findings)
    status = "needs_review" if severities["high"] else "validation_required"
    if ml["parsed_units"] == 0 and not severities["high"]:
        status = "insufficient_evidence"
    plan = build_test_plan(discovery, is_ml)
    if len(plan) > 5000:
        raise ValueError(
            "Review has more than 5,000 test checks; upload a smaller project scope"
        )
    budget = apply_budget(plan, budget_seconds, estimates or {})
    return {
        "analysis_type": "repository_ml_review",
        "execution_performed": False,
        "summary": summary,
        "safety": {
            "status": status,
            "certified_safe": False,
            "high_findings": severities["high"],
            "medium_findings": severities["medium"],
            "low_findings": severities["low"],
            "risk_basis": "Static indicators; not a failure probability or a security certification",
        },
        "findings": sorted(
            findings,
            key=lambda item: (
                {"high": 0, "medium": 1, "low": 2}[item["severity"]],
                item["path"] or "",
                item["line"] or 0,
            ),
        ),
        "models": ml["models"],
        "artifacts": ml["artifacts"],
        "ml_signals": ml["signals"],
        "static_analysis": static,
        "test_discovery": discovery,
        "test_plan": plan,
        "budget": budget,
        "coverage": {
            "parsed_python_units": ml["parsed_units"],
            "skipped": ml["skipped"],
            "scope": "Python source and notebook code cells; other languages are inventoried and their test files may be discovered, but ML behavior is not parsed",
        },
        "missing_evidence": [
            "Actual test outcomes and runtimes",
            "Dataset quality, labels, and deployment distribution",
            "Held-out model metrics and calibration",
            "Artifact provenance and dependency vulnerability assessment",
        ],
        "limitations": [
            "Model and API detection uses imported names and call patterns; custom wrappers, reassigned aliases, dynamic code, and execution reachability are not resolved.",
            "Notebook cells are inspected in document order, which may differ from their actual execution order. Python syntax is checked with the server's parser version.",
            "Repository code, notebooks, and model artifacts were not executed or deserialized.",
            "Recommendations are a fail-fast review sequence, not a verified test dependency graph.",
            "Application suggestions describe model families; domain suitability requires representative validation.",
            "No numerical runtime savings or future accuracy can be established from source alone.",
        ],
    }
