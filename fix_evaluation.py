from pathlib import Path

changes = {}


def read(path):
    if path in changes:
        return changes[path]

    return Path(path).read_text(encoding="utf-8-sig")


def replace(path, old, new):
    content = read(path)

    if new in content:
        return

    if content.count(old) != 1:
        raise RuntimeError(f"Unexpected source: {path}")

    changes[path] = content.replace(old, new, 1)


analytics = "backend/app/continuous/analytics.py"

content = read(analytics)

start = content.index("        valid = bool(")
end = content.index("        item = {", start)

changes[analytics] = (
    content[:start]
    + """        limitations = []

        if not run["complete"]:
            limitations.append("Incomplete execution report")

        if run["run_mode"] not in ("full", "shadow"):
            limitations.append("Full-suite outcomes required")

        if run["status"] != "feasible":
            limitations.append(
                f"Recommendation is {run['status']}"
            )

        if run["selected_at"] > run["started_at"]:
            limitations.append(
                "Recommendation was generated after execution started"
            )

        if latest_receipt is None or latest_receipt >= before:
            limitations.append(
                "Report receipt is unavailable or outside the evaluation window"
            )

        if counts["observed"] != run["candidate_count"]:
            limitations.append(
                f"Observed {counts['observed']} of "
                f"{run['candidate_count']} candidate tests"
            )

        if counts["observed"] != counts["matched"]:
            limitations.append(
                "Execution test identities do not match recommendation candidates"
            )

        if counts["ineligible"]:
            limitations.append(
                f"{counts['ineligible']} tests have unresolved, skipped, "
                "or error outcomes"
            )

        valid = not limitations
"""
    + content[end:]
)

replace(
    analytics,
    """            "limitation": None
            if valid
            else "Requires a complete, temporally matched full-suite report with resolved passed/failed outcomes",""",
    """            "limitation": "; ".join(limitations) if limitations else None,""",
)

statistics = "backend/app/continuous/statistics.py"

content = read(statistics)

start = content.index("    reasons = []", content.index("def readiness("))
end = content.index("    return {", start)

changes[statistics] = (
    content[:start]
    + """    reasons = []

    required_failures = max(
        20,
        policy.minimum_failure_observations,
    )

    evaluated_runs = evidence["evaluated_runs"] if evidence else 0

    observed_failures = (
        evidence["observed_failures"] or 0
        if evidence
        else 0
    )

    recall = evidence["failure_recall"] if evidence else None

    stale = (
        summary["last_execution_at"] is not None
        and summary["last_execution_at"]
        < before - timedelta(days=policy.stale_days)
    )

    if not summary["executions"]:
        reasons.append("No execution reports have been ingested")

    if stale:
        reasons.append("Execution history is stale")

    history_reasons = []

    if summary["full_runs"] < policy.minimum_full_runs:
        history_reasons.append(
            f"Verified full-suite runs: "
            f"{summary['full_runs']}/{policy.minimum_full_runs}"
        )

    if summary["eligible_executions"] < policy.minimum_observations:
        history_reasons.append(
            f"Eligible test observations: "
            f"{summary['eligible_executions']}/{policy.minimum_observations}"
        )

    if (
        summary["duration_coverage"] is None
        or summary["duration_coverage"] < 1
    ):
        history_reasons.append(
            "Some tests have no usable positive duration"
        )

    reasons.extend(history_reasons)

    if evaluated_runs < policy.minimum_shadow_runs:
        reasons.append(
            f"Evaluated shadow runs: "
            f"{evaluated_runs}/{policy.minimum_shadow_runs}"
        )

    if observed_failures < required_failures:
        reasons.append(
            f"Matched failure observations: "
            f"{observed_failures}/{required_failures}"
        )

    if recall is None:
        reasons.append(
            "Failure recall is unavailable until matched failures are observed"
        )
    elif recall < policy.minimum_shadow_recall:
        reasons.append(
            f"Failure recall {recall:.1%} is below the required "
            f"{policy.minimum_shadow_recall:.1%}"
        )

    if not summary["executions"]:
        state = "collecting_data"
    elif stale:
        state = "degraded_or_stale"
    elif history_reasons:
        state = "insufficient_history"
    elif reasons:
        state = "shadow_evaluation"
    else:
        state = "ready_for_selective_testing"

"""
    + content[end:]
)

page = "frontend/src/pages/Repositories.jsx"

replace(
    page,
    """function Readiness({ detail, setTab }) {
  const { readiness, analytics } = detail;
  return (""",
    """function Readiness({ detail, setTab }) {
  const { readiness, analytics } = detail;

  const requiredFailures = Math.max(
    20,
    readiness.policy.minimum_failure_observations,
  );

  const requirements = [
    {
      name: "Verified full-suite runs",
      value: readiness.history.full_runs,
      target: readiness.policy.minimum_full_runs,
    },
    {
      name: "Eligible test observations",
      value: readiness.history.eligible_executions,
      target: readiness.policy.minimum_observations,
    },
    {
      name: "Duration coverage (%)",
      value:
        readiness.history.duration_coverage == null
          ? null
          : readiness.history.duration_coverage * 100,
      target: 100,
    },
    {
      name: "Evaluated shadow runs",
      value: analytics.evaluated_runs,
      target: readiness.policy.minimum_shadow_runs,
    },
    {
      name: "Matched failure observations",
      value: analytics.observed_failures,
      target: requiredFailures,
    },
    {
      name: "Failure recall (%)",
      value:
        analytics.failure_recall == null
          ? null
          : analytics.failure_recall * 100,
      target: readiness.policy.minimum_shadow_recall * 100,
    },
  ];

  const completed = requirements.filter(
    (item) => item.value != null && item.value >= item.target,
  ).length;

  return (""",
)

content = read(page)

start = content.index(
    '      <div className="readiness-evidence">',
    content.index("function Readiness("),
)

end = content.index(
    "      {readiness.reasons.length",
    start,
)

changes[page] = (
    content[:start]
    + """      <h3>Evidence requirements</h3>

      <p>
        {completed} of {requirements.length} numerical evidence
        requirements satisfied. The backend remains authoritative.
      </p>

      <div className="readiness-evidence">
        {requirements.map((item) => {
          const value = item.value;
          const percentage =
            value == null
              ? 0
              : Math.min(100, (value / item.target) * 100);

          return (
            <div key={item.name}>
              <span>{item.name}</span>
              <strong>
                {value == null
                  ? "Awaiting evidence"
                  : Number(value.toFixed(2)).toLocaleString()}
                {" / "}
                {Number(item.target.toFixed(2)).toLocaleString()}
              </strong>

              <progress
                aria-label={item.name}
                value={percentage}
                max={100}
                style={{ width: "100%" }}
              />

              <small>
                {value == null
                  ? "Not measured"
                  : value >= item.target
                    ? "Requirement met"
                    : "More evidence required"}
              </small>
            </div>
          );
        })}
      </div>

      <p className="repository-note">
        Historical GitHub artifacts can establish past test outcomes,
        but do not prove complete full-suite execution.
      </p>

"""
    + content[end:]
)

replace(
    page,
    """function Shadow({ detail }) {
  const { analytics } = detail;""",
    """function Shadow({ detail, setTab }) {
  const { analytics } = detail;

  const evaluated = analytics.items.filter(
    (item) => item.evaluable,
  );

  const reductions = evaluated
    .map((item) => item.estimated_runtime_reduction)
    .filter((value) => Number.isFinite(value));

  const estimatedReduction = reductions.length
    ? reductions.reduce((sum, value) => sum + value, 0) /
      reductions.length
    : null;""",
)

replace(
    page,
    """          <span>Evaluated runs</span>
        </div>""",
    """          <span>Evaluated runs</span>
        </div>

        <div>
          <strong>{analytics.linked_runs}</strong>
          <span>Linked CI runs</span>
        </div>

        <div>
          <strong>
            {analytics.linked_runs - analytics.evaluated_runs}
          </strong>
          <span>Runs awaiting valid evidence</span>
        </div>

        <div>
          <strong>{analytics.observed_failures ?? "Not measured"}</strong>
          <span>Matched failures</span>
        </div>

        <div>
          <strong>{analytics.caught_failures ?? "Not measured"}</strong>
          <span>Failures covered by recommendations</span>
        </div>

        <div>
          <strong>{percent(estimatedReduction)}</strong>
          <span>Mean estimated runtime reduction</span>
        </div>""",
)

replace(
    page,
    """            Run the trusted CI workflow in shadow mode to begin evaluating
            recommendations.""",
    """            Run the trusted CI workflow in shadow mode.
            Imported historical reports and static source analysis
            cannot substitute for matched execution evidence.""",
)

replace(
    page,
    """      {analytics.items.length ? (""",
    """      <p className="repository-note">
        Estimated runtime reduction is based on test-duration estimates.
        Actual CI wall-clock savings are not measured by shadow execution.
      </p>

      <div className="repository-toolbar">
        <button
          className="button primary"
          onClick={() => setTab("Integration")}
        >
          Connect CI workflow
        </button>

        <button
          className="button secondary"
          onClick={() => setTab("Recommendations")}
        >
          Review recommendations
        </button>
      </div>

      {analytics.items.length ? (""",
)

replace(
    page,
    """{tab === "Shadow" && <Shadow detail={detail} />}""",
    """{tab === "Shadow" && (
              <Shadow detail={detail} setTab={setTab} />
            )}""",
)

for path, content in changes.items():
    if path.endswith(".py"):
        compile(content, path, "exec")

for path, content in changes.items():
    Path(path).write_text(content, encoding="utf-8")
    print(f"Updated: {path}")

print("Readiness and shadow evaluation updated")
