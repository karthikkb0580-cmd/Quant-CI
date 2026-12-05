# Theme and integration verification

5 December 2026

## Frontend

Dark mode now uses charcoal `#202125`, with lighter grey surfaces and readable borders. The theme toggle starts an organic liquid spread from its own position, changes the theme after coverage, then dissolves the overlay. The transition lasts 800 ms, prevents overlapping switches, preserves form state, and cleans up timers. Reduced-motion users switch immediately.

Frontend lint, formatting, production build, and all 29 unit tests passed. All 24 browser tests passed through `http://127.0.0.1:4173`, including both themes, accessibility, mobile layouts, liquid-transition completion, preserved form input, source uploads, model-review output, optimization, readiness, credentials, and repository policy.

The preview uses the existing relative `/api` requests. `QUANTCI_API_PROXY` now optionally selects the development/preview upstream without exposing credentials in the browser. The default remains localhost:8000. This verification used localhost:8010, an isolated PostgreSQL-backed test API. The hosted rewrite configuration was not changed or deployed.

## Backend and ML

`DATABASE_URL=postgresql://quantci_test@127.0.0.1:55433/postgres` with `.venv/Scripts/python.exe -m pytest backend/tests tests --postgres -q --tb=short`: **811 passed in 207.21 seconds**, no skips.

Coverage includes ingestion, ownership, temporal isolation, conservative recommendations, mandatory constraints, PostgreSQL migrations, real CI client execution, historical ML baselines, calibration, model compatibility, and source/model review. Production repository scoring remains the existing beta-binomial estimator and greedy risk-per-second selection. Research training/evaluation is separate; no new live trained model or measured prediction accuracy is claimed.

No backend or ML code change was needed to pass these checks. Repository browser tests mock external GitHub discovery/collection triggering, then exercise real local API persistence and recommendations. Successful authenticated live GitHub artifact backfill remains unverified without suitable authorized reports. Passing local tests does not establish error-free operation in every environment.

## Scope and limitations

The historical protected-file check identifies README changes and two removed README backups from intervening repository commits. They were not edited or restored by this update. The protected backend, migration, and workflow files still match that baseline.

The existing deferred Three.js bundle-size advisory remains. No deployment, production migration, or retraining was performed.
