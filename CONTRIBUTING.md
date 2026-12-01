# Working on QuantCI

Use Python 3.14 and Node 22.12 or newer. Install Python dependencies from `requirements.txt` and frontend dependencies with `npm ci` inside `frontend`. Follow [database setup](docs/POSTGRESQL.md) for PostgreSQL.

## File ownership

Keep route-level React views in `frontend/src/pages`, reusable components in `components`, stateful behavior in `hooks`, and pure utilities in `lib`. Colocate frontend unit tests with the code they exercise. Browser workflows belong in `frontend/e2e`.

Keep HTTP concerns in `backend/app/api` and data processing in the relevant domain package. Production Python modules do not use a `test_` prefix. Backend regressions belong in `backend/tests`; research regressions belong in `tests`. See [architecture](docs/ARCHITECTURE.md) for the complete layout.

## Style and checks

`.editorconfig` defines whitespace and encoding. Ruff formats Python; Prettier formats the frontend. Use descriptive names, small functions, and comments explaining non-obvious constraints. Preserve public API contracts unless a reviewed behavior change requires otherwise.

```powershell
Set-Location E:\QuantCI
.\.venv\Scripts\python.exe -m ruff format backend src tests scripts/validation
.\.venv\Scripts\python.exe -m ruff check backend src tests scripts/validation
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
.\.venv\Scripts\python.exe -m pytest backend/tests tests -q --postgres
.\.venv\Scripts\python.exe -m scripts.validation.verify_results
Set-Location frontend
npm run format
npm run lint
npm test
npm run build
```

CI checks formatting rather than changing files. Run the browser suite against a freshly restarted API after a frontend build; details are in [app validation](docs/APP_VALIDATION.md).

Keep local review copies, screenshots, and test reports under ignored `.validation`. Never commit `.env`, database files, Docker storage, dependency directories, or credentials. Preserve versioned research artifacts; when correcting evidence, document the calculation and provenance. Do not describe historical recall or estimated durations as guaranteed production outcomes.
