param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 55432
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$configurationPath = Join-Path $projectRoot '.env'
if (Test-Path -LiteralPath $configurationPath) {
    throw 'An .env file already exists. Update it directly; this script will not overwrite credentials.'
}

$passwordBytes = New-Object byte[] 32
$random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $random.GetBytes($passwordBytes)
} finally {
    $random.Dispose()
}
$databasePassword = [BitConverter]::ToString($passwordBytes).Replace('-', '').ToLowerInvariant()
$configuration = @(
    'QUANTCI_ENV=development'
    'POSTGRES_DB=quantci'
    'POSTGRES_USER=quantci'
    "POSTGRES_PORT=$Port"
    "POSTGRES_PASSWORD=$databasePassword"
    "DATABASE_URL=postgresql+psycopg://quantci:${databasePassword}@127.0.0.1:$Port/quantci"
)
[System.IO.File]::WriteAllLines($configurationPath, $configuration)
Write-Output "Created .env for PostgreSQL on port $Port. Credentials were not printed."
