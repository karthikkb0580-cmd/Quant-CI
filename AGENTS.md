# QuantCI engineering map

## Start here

- Product and architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- Live repository rules: [docs/LIVE_REPOSITORY_INTELLIGENCE.md](docs/LIVE_REPOSITORY_INTELLIGENCE.md).
- Local startup, checks, and known gaps: [docs/ENGINEERING_HARNESS.md](docs/ENGINEERING_HARNESS.md).
- Source review: [docs/ML_PROJECT_REVIEW.md](docs/ML_PROJECT_REVIEW.md).
- Deployment: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Boundaries

- React pages and hooks live in `frontend/src`; API transport belongs in `frontend/src/lib`.
- FastAPI routes live in `backend/app/api`; repository ownership, credentials, collection, and jobs live in `backend/app/continuous`.
- Keep research evaluation separate from live repository decisions. Never substitute research results, fabricated history, or placeholder metrics for user evidence.
- Source inspection must not execute uploaded code. Preserve upload limits, ownership checks, cancellation, and conservative full-suite fallback.
- Keep secrets out of tracked files, screenshots, logs, URLs, and reports. `.quantci` and `.validation` are local runtime state.

## Change and verify

1. Reproduce the problem and inspect the affected module and tests.
2. Make a focused change; preserve unrelated user edits.
3. Add regression coverage for behavior changes, then run the relevant scope with `python -m scripts.validate_local`.
4. Use `--postgres` for database behavior. Browser checks require a running app and an isolated workspace for tests that create repositories.
5. Report actual checks, skips, failures, and remaining gaps. Do not equate local success with a deployed fix.
6. Update the linked runbook when commands or operational assumptions change.

## Product constraints

Keep QuantCI branding without a version suffix, concise copy, charcoal dark mode, reduced-motion support, and real empty states. A passing source review is not proof of security, ML accuracy, or successful test execution.
