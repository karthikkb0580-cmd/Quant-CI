$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$pgBin = 'C:/Program Files/PostgreSQL/19/bin'
$pgData = Join-Path $PSScriptRoot '.validation/live-postgres'
if (-not (Test-Path $python)) { throw 'The QuantCI Python environment is missing.' }
if (-not (Test-Path "$pgBin/pg_isready.exe")) { throw 'PostgreSQL 19 is required for this local launcher.' }
& "$pgBin/pg_isready.exe" -h 127.0.0.1 -p 55433 | Out-Null
if ($LASTEXITCODE -ne 0) {
    if (-not (Test-Path "$pgData/PG_VERSION")) { throw 'The existing local PostgreSQL data directory is missing.' }
    $pgLog = Join-Path $PSScriptRoot '.validation/live-postgres.log'
    Start-Process -FilePath "$pgBin/pg_ctl.exe" -ArgumentList "-D `"$pgData`" -l `"$pgLog`" -o `"-p 55433 -h 127.0.0.1`" -w start" -WindowStyle Hidden -Wait
    & "$pgBin/pg_isready.exe" -h 127.0.0.1 -p 55433 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Local PostgreSQL could not start.' }
}
Push-Location frontend
try {
    npm run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
} finally { Pop-Location }
$env:DATABASE_URL = 'postgresql://quantci_test@127.0.0.1:55433/postgres'
$env:QUANTCI_ENV = 'development'
$env:QUANTCI_SOURCE_WORKER_ENABLED = 'true'
$env:QUANTCI_PUBLIC_ORIGIN = 'http://127.0.0.1:8000'
$env:GITHUB_OAUTH_CLIENT_ID = ' '
$env:GITHUB_APP_CLIENT_ID = ' '
& $python -m scripts.serve_local
if ($LASTEXITCODE -ne 0) { throw 'QuantCI could not start. Check whether port 8000 is in use.' }
