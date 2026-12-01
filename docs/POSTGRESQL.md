# PostgreSQL history store

Run these commands in PowerShell from `E:\QuantCI`. Keep the original SQLite database: the research and evaluation command-line tools still accept that file. The API uses PostgreSQL whenever `DATABASE_URL` is set. There is no automatic fallback after a PostgreSQL error. Production mode requires a `postgresql+psycopg` URL.

## First setup

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\scripts\setup_postgres.ps1
docker compose up -d --wait postgres
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m backend.app.history.migrate_sqlite --expected-rows 706691
```

Skip `setup_postgres.ps1` if `.env` already exists. It deliberately refuses to overwrite credentials. Use `.env.example` to configure an existing PostgreSQL installation instead of Docker. URL-encode special characters in passwords used in `DATABASE_URL`.

The default local port is 55432 to avoid an existing installation on 5432. The Compose service only binds to `127.0.0.1`. Its named volume persists when containers stop. Do not remove the volume to resolve an ordinary startup or authentication error.

The initial transfer requires empty destination tables. It copies `ci_executions` and `import_sources` in bounded batches using psycopg COPY. The source is opened read-only in a single SQLite snapshot. A PostgreSQL transaction protects the copy; verification compares counts, all row values via SHA-256, and per-project counts before commit. Existing execution IDs are preserved and the PostgreSQL identity sequence is advanced. Interrupted or failed transfers must be retried only after the database is healthy.

Expected successful report:

```json
{
    "status": "migrated",
    "tables": { "ci_executions": 706691, "import_sources": 2 },
    "projects": { "activemq": 159402, "hbase": 547289 }
}
```

Use this read-only comparison for a previously completed transfer; it does not insert duplicates:

```powershell
.\.venv\Scripts\python.exe -m backend.app.history.migrate_sqlite --expected-rows 706691 --verify-only
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

Expected: `status` is `verified`, revision is `0001_history`, and Alembic reports no new upgrade operations.

## Run and check the API

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another PowerShell window:

```powershell
$history = Invoke-RestMethod 'http://127.0.0.1:8000/api/optimization/historical-tests?repository=activemq&limit=5'
$history.returned_count
$payload = @{
    repository = 'activemq'
    budget_seconds = 10
    candidates = @($history.tests | ForEach-Object {
        @{ test_id = $_.test_id; estimated_duration = $_.estimated_duration }
    })
} | ConvertTo-Json -Depth 5
$selection = Invoke-RestMethod 'http://127.0.0.1:8000/api/optimization/select-from-history' -Method Post -ContentType 'application/json' -Body $payload
$selection.estimated_duration_seconds -le 10
```

Expected: five historical tests, then `True`. Scores and duration estimates use the existing training manifest only; validation and test partitions are excluded.

## Regression checks

```powershell
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
New-Item -ItemType Directory -Path 'E:\QuantCI\.temp' -Force | Out-Null
$env:TEMP = 'E:\QuantCI\.temp'
$env:TMP = 'E:\QuantCI\.temp'
.\.venv\Scripts\python.exe -m pytest backend/tests tests -q --postgres --tb=short
.\.venv\Scripts\python.exe -m ruff check backend src tests
.\.venv\Scripts\python.exe -m pip check
Set-Location .\frontend
npm run lint
npm test
npm run build
```

`--postgres` runs database tests in randomly named schemas and removes only those test schemas afterward. Without this flag, the database integration tests are skipped. The thread limits match CI and avoid a native Qiskit Aer import crash observed on this Windows machine.

Ruff checks the application, migration, research, and test code; archived backups are excluded. Frontend ESLint treats warnings as failures. See [app validation](APP_VALIDATION.md) for browser checks, current behavior, and remaining product limitations.

## Connection settings and recovery

SQLAlchemy pools connections with pre-ping and a 30-minute recycle interval. `.env` can override pool size, overflow, checkout timeout, connect timeout, and PostgreSQL statement timeout using the variables in `.env.example`. Queries bind parameters; SQLAlchemy hides SQL parameter values in errors. The API returns a generic 503 when historical data cannot be read.

- Connection failure: run `docker compose ps` and `docker compose logs --tail 40 postgres`. Check the port and credentials without pasting secrets into logs or chats.
- Disk full: check free space on the drive containing Docker's virtual disk, not just the repository drive. This dataset's SQLite file is about 1 GB; allow additional space for PostgreSQL tables, indexes, transaction logs, and container images. Move Docker's disk through its supported storage settings before retrying.
- Nonempty destination: use `--verify-only`. Never truncate existing history to make the transfer run.
- Count mismatch: check that the intended source is selected with `--source` and provide its verified count with `--expected-rows`. A mismatch prevents commit.
- SQLite compatibility: with the API stopped, clear `DATABASE_URL` and use development mode to read the original SQLite data again. This does not copy later PostgreSQL writes back into SQLite.

References: [SQLAlchemy engines](https://docs.sqlalchemy.org/en/20/core/engines.html), [psycopg COPY](https://www.psycopg.org/psycopg3/docs/basic/copy.html), [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html), [Docker Windows installation and data-root flags](https://docs.docker.com/desktop/setup/install/windows-install/).
