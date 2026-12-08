# QuantCI engineering harness

Updated 8 December 2026. This is the current local runbook; older dated validation reports describe earlier revisions.

This repository applies the short navigation map, repository-owned knowledge, and executable feedback loop described in [OpenAI's harness engineering article](https://openai.com/index/harness-engineering/). It is not an OpenAI certification or a new runtime dependency.

## Local application

From the repository root, run `powershell -NoProfile -File .\Start-QuantCI.ps1`.
The Windows launcher uses the existing PostgreSQL 19 cluster on port 55433, builds the frontend, and serves the complete app at `http://127.0.0.1:8000`.
It enables the source worker and migrates a dedicated persistent `quantci_local` schema. It never drops the schema or inserts demonstration repositories/history.
The existing database data directory and Python/Node dependencies must already be installed.

Owner access is stored in ignored `.quantci/local-access.json`. To connect the repository workspace, copy its `token` value into the Owner credential field; do not publish this file. Local startup disables hosted GitHub OAuth client IDs so localhost does not reuse a hosted callback configuration. Public source review and manual optimization require no owner credential.

## Repeatable checks

Use `.venv/Scripts/python.exe -m scripts.validate_local --scope frontend` for frontend lint, formatting, tests, and build.
Use `.venv/Scripts/python.exe -m scripts.validate_local --scope backend --postgres` with `DATABASE_URL` configured for real database integration tests in temporary schemas.
Omit `--postgres` only when database tests are intentionally skipped. `--dry-run` prints the exact commands without executing them. The runner stops at the first failing command.

For browser checks, set `QUANTCI_TEST_URL` and run `npm run test:e2e` from `frontend`. Repository-writing tests require `QUANTCI_BROWSER_SESSION` from `scripts.validation.serve_continuous_preview`; keep these on that isolated API, not the persistent presentation workspace.
Hosted checks in `tests/production` are deliberately separate. The existing Verify public deployment workflow compares actual frontend/backend revisions; do not hide mismatches or rewrite revision values to pass it.

## Verified and remaining gaps

- Existing full regression run: 987 passed; one hosted revision mismatch failed. Four new authentication tests passed separately, including real PostgreSQL browser-session validation.
- Frontend: 72 tests, lint, formatting, and build passed. The existing deferred Three.js bundle-size advisory remains.
- Final persistent-app browser run: 23 passed. Repository registration, policy, recommendation, and credential revocation passed separately against the isolated API with mocked external discovery.
- Real public GitHub analysis produced a visible report with 42 files and 14 recommended checks. No fake repository history was inserted.
- Persistent startup reused the same owner credential; authenticated repository access and the empty workspace were verified.
- The public frontend and backend currently expose different commit revisions. No hosted deployment was performed. Authenticated GitHub artifact backfill and live GitHub OAuth sign-in were not verified in this session.

## Maintenance

Keep fixes tied to reproducible failures. Preserve test isolation, update this runbook with changed commands, and retain explicit distinction between local verification and deployment. Architecture rules are recorded in AGENTS.md; broad automated architecture enforcement is not yet implemented.
