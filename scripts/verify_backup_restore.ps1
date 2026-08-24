param(
    [string]$ProjectName = "hcheck-restore-drill"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

if ($ProjectName -ne "hcheck-restore-drill") {
    throw "Refusing to run with a non-disposable project name."
}

$workspace = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$composeFile = Join-Path $workspace "docker-compose.production.yml"
$envFile = Join-Path $workspace ".env.production"
$restorePath = Join-Path $workspace ".restore-drill-temp"
$restoreDatabase = "hcheck_restore_drill"

if (-not $restorePath.StartsWith($workspace, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Restore path escaped the workspace."
}
if (Test-Path -LiteralPath $restorePath) {
    Remove-Item -LiteralPath $restorePath -Recurse -Force
}
New-Item -ItemType Directory -Path $restorePath | Out-Null

function Invoke-Compose {
    & docker compose -p $ProjectName --env-file $envFile -f $composeFile @args
    if ($LASTEXITCODE -ne 0) {
        throw "Docker Compose command failed with exit code $LASTEXITCODE"
    }
}

try {
    Invoke-Compose up -d postgres
    Invoke-Compose run --rm --build migrate

    $storageId = (& docker compose -p $ProjectName --env-file $envFile -f $composeFile run --rm --no-deps --build --entrypoint python backend -c "from evidence_storage import EvidenceStorage; print(EvidenceStorage.from_env().put(b'restore-drill-only'))" | Select-Object -Last 1).Trim()
    if ($LASTEXITCODE -ne 0 -or $storageId -notmatch '^[0-9a-f]{32}$') {
        throw "Unable to create isolated encrypted evidence fixture."
    }

    Invoke-Compose up -d --build backup

    $backupReady = $false
    for ($attempt = 0; $attempt -lt 45; $attempt++) {
        $logs = (& docker compose -p $ProjectName --env-file $envFile -f $composeFile logs --no-color backup 2>&1 | Out-String)
        if ($logs -match 'snapshot [0-9a-f]+ saved') {
            $backupReady = $true
            break
        }
        Start-Sleep -Seconds 2
    }
    if (-not $backupReady) {
        throw "Backup snapshot was not created within 90 seconds."
    }
    Invoke-Compose stop backup

    Invoke-Compose run --rm --no-deps -v "${restorePath}:/restore" --entrypoint restic backup restore latest --target /restore

    Invoke-Compose exec -T postgres createdb -U hcheck_app $restoreDatabase
    Invoke-Compose run --rm --no-deps -v "${restorePath}:/restore" --entrypoint sh backup -c 'dump=$(find /restore -type f -name "*.dump" | head -n 1); test -n "$dump"; url=$(cat /run/secrets/database_url); restore_url="${url%/*}/hcheck_restore_drill"; pg_restore --no-owner --no-acl --dbname="$restore_url" "$dump"'

    $revision = (& docker compose -p $ProjectName --env-file $envFile -f $composeFile exec -T postgres psql -U hcheck_app -d $restoreDatabase -tAc "SELECT version_num FROM alembic_version;").Trim()
    if ($LASTEXITCODE -ne 0 -or $revision -ne "0004_auditor_role") {
        throw "Restored database migration revision is invalid."
    }

    $tableCount = [int]((& docker compose -p $ProjectName --env-file $envFile -f $composeFile exec -T postgres psql -U hcheck_app -d $restoreDatabase -tAc "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';").Trim())
    if ($LASTEXITCODE -ne 0 -or $tableCount -lt 10) {
        throw "Restored database schema is incomplete."
    }

    $env:EVIDENCE_STORAGE_DIR = Join-Path $restorePath "evidence"
    $env:EVIDENCE_ENCRYPTION_KEY_FILE = Join-Path $workspace "secrets\evidence_key.txt"
    $env:PYTHONPATH = Join-Path $workspace "backend"
    $evidenceOk = & (Join-Path $workspace "backend\venv\Scripts\python.exe") -c "from evidence_storage import EvidenceStorage; import sys; sys.exit(0 if EvidenceStorage.from_env().get('$storageId') == b'restore-drill-only' else 1)"
    if ($LASTEXITCODE -ne 0) {
        throw "Restored encrypted evidence could not be decrypted."
    }

    Write-Output "BACKUP_RESTORE_DRILL=PASS"
    Write-Output "RESTORED_REVISION=$revision"
    Write-Output "RESTORED_TABLE_COUNT=$tableCount"
    Write-Output "RESTORED_ENCRYPTED_EVIDENCE=PASS"
}
finally {
    & docker compose -p $ProjectName --env-file $envFile -f $composeFile down -v --remove-orphans | Out-Null
    if (Test-Path -LiteralPath $restorePath) {
        $resolvedRestorePath = (Resolve-Path -LiteralPath $restorePath).Path
        if (-not $resolvedRestorePath.StartsWith($workspace, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to remove a path outside the workspace."
        }
        Remove-Item -LiteralPath $resolvedRestorePath -Recurse -Force
    }
}
