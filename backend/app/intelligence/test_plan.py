from decimal import Decimal

STAGES = [
    (
        "source",
        "Source and configuration checks",
        "Resolve syntax and configuration failures before starting any runtime tests.",
        "All source parses, required configuration is documented, and imports can be checked in an isolated environment.",
        "Review parser findings and verify the package manifest and entry point.",
    ),
    (
        "security",
        "Artifact and input safety",
        "Review unsafe loading and exposed credentials before executing code or loading weights.",
        "Artifacts have trusted provenance; credentials are externalized; unsafe inputs are rejected.",
        "Review flagged loader calls; add tests for untrusted paths, malformed inputs, and secrets handling.",
    ),
    (
        "data",
        "Data schema and split isolation",
        "Reject invalid data and train/test leakage before spending time on training.",
        "Required columns, shapes, dtypes, missing values, labels, and group/time separation are checked.",
        "Create tiny valid and invalid fixtures; assert that train and held-out records do not overlap.",
    ),
    (
        "preprocessing",
        "Preprocessing unit tests",
        "Catch feature and transform mistakes on small inputs before running the model.",
        "Transforms fit only on training data, preserve feature order, and handle unseen categories.",
        "Test fit/transform separately with a fixed training fixture and a held-out fixture.",
    ),
    (
        "unit",
        "Unit and inference smoke tests",
        "Use small deterministic cases to catch local failures before expensive checks.",
        "Known inputs produce valid output shapes and finite values; ordinary unit assertions pass.",
        "Test one representative sample, an empty input, malformed shapes, and a boundary input.",
    ),
    (
        "training",
        "Tiny training and reproducibility",
        "Check the training loop with a small fixed dataset before a full run.",
        "A short training run completes, seeds are controlled, and loss/weights remain finite.",
        "Use a small dataset and a fixed seed; test serialization round trips only with trusted artifacts.",
    ),
    (
        "evaluation",
        "Held-out model evaluation",
        "Assess usefulness only after data and model behavior checks pass.",
        "A task-appropriate metric beats a stated baseline on untouched data, with per-group analysis.",
        "Define acceptance thresholds before evaluation; report uncertainty, class balance, and subgroup results.",
    ),
    (
        "integration",
        "Integration and robustness",
        "Check the complete inference path after its individual pieces pass.",
        "API, preprocessing, model, and response contracts agree; invalid inputs fail cleanly.",
        "Exercise the deployed interface with realistic, missing, oversized, and out-of-distribution inputs.",
    ),
    (
        "performance",
        "Performance and resource budget",
        "Measure latency and memory after correctness checks to avoid benchmarking broken behavior.",
        "Warm and cold latency, throughput, memory, and quality satisfy declared deployment limits.",
        "Benchmark representative batches and record actual test durations for the next CI selection.",
    ),
]
ML_STAGES = {"data", "preprocessing", "training", "evaluation"}


def classify_test(identifier):
    name = identifier.lower()
    for stage, words in [
        ("security", ("security", "unsafe", "auth", "secret", "traversal")),
        ("data", ("schema", "split", "leakage", "dataset", "missing_value")),
        ("preprocessing", ("preprocess", "transform", "scaler", "feature")),
        ("performance", ("performance", "benchmark", "latency", "memory")),
        ("evaluation", ("accuracy", "metric", "evaluation", "recall", "fairness")),
        ("training", ("train", "reproduc", "seed")),
        ("integration", ("integration", "e2e", "api")),
    ]:
        if any(word in name for word in words):
            return stage
    return "unit"


def build_test_plan(discovery, is_ml):
    groups = {stage[0]: [] for stage in STAGES}
    parsed_files = set()
    for case in discovery["python_test_cases"]:
        parsed_files.add(case["file"])
        groups[classify_test(case["id"])].append(
            {
                "id": case["id"],
                "title": case["id"],
                "path": case["file"],
                "line": case["line"],
                "kind": "existing_test",
                "invocation": ["python", "-m", "pytest", case["id"], "-q"],
            }
        )
    for path in discovery["test_files"]:
        if path not in parsed_files:
            groups[classify_test(path)].append(
                {
                    "id": path,
                    "title": path,
                    "path": path,
                    "line": None,
                    "kind": "existing_test_file",
                    "invocation": None,
                }
            )
    plan = []
    previous_stage = None
    for stage, title, reason, expected, instructions in STAGES:
        if stage in ML_STAGES and not is_ml and not groups[stage]:
            continue
        items = groups[stage] or [
            {
                "id": f"recommended:{stage}",
                "title": title,
                "path": None,
                "line": None,
                "kind": "recommended_check",
                "invocation": None,
            }
        ]
        for item in sorted(items, key=lambda item: item["id"]):
            plan.append(
                {
                    **item,
                    "order": len(plan) + 1,
                    "stage": stage,
                    "stage_title": title,
                    "reason": reason,
                    "expected_result": expected,
                    "instructions": instructions,
                    "prerequisite": previous_stage,
                    "ordering_basis": "Fail-fast stage order; existing tests are classified by name, not a proven dependency graph",
                    "estimated_seconds": None,
                    "duration_source": "unknown",
                    "test_status": "not_run",
                }
            )
        previous_stage = stage
    return plan


def apply_budget(plan, seconds, estimates):
    identifiers = {item["id"] for item in plan}
    if set(estimates) - identifiers:
        raise ValueError("Duration estimates must refer to checks in this report")
    budget = Decimal(str(seconds))
    used = Decimal(0)
    waiting = False
    for item in plan:
        value = estimates.get(item["id"])
        item["estimated_seconds"] = value
        item["duration_source"] = "user_estimate" if value is not None else "unknown"
        if value is None:
            item["budget_status"] = "duration_needed"
            waiting = True
        elif waiting:
            item["budget_status"] = "blocked_by_earlier_check"
        elif used + Decimal(str(value)) <= budget:
            item["budget_status"] = "scheduled"
            used += Decimal(str(value))
        else:
            item["budget_status"] = "deferred_by_budget"
            waiting = True
    return {
        "requested_seconds": seconds,
        "scheduled_seconds": float(used),
        "remaining_seconds": float(budget - used),
        "scheduled_checks": sum(item["budget_status"] == "scheduled" for item in plan),
        "unmeasured_checks": sum(item["estimated_seconds"] is None for item in plan),
        "duration_source": "user_estimates_only",
        "measured_savings_seconds": None,
        "strategy": "Preserve fail-fast order; stop scheduling at the first unknown duration or over-budget check. Later checks are not silently promoted.",
    }
