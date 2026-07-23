param(
    [switch]$SkipTests,
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $repoRoot "backend"
$frontendRoot = Join-Path $repoRoot "frontend"

function Assert-LastExitCode {
    if ($LASTEXITCODE -ne 0) {
        throw "Verification command failed with exit code $LASTEXITCODE."
    }
}

Push-Location $backendRoot
try {
    $env:PYTHONPATH = "."
    & $Python -m ruff check app tests
    Assert-LastExitCode
    & $Python -m compileall -q app tests
    Assert-LastExitCode
    & $Python -m alembic upgrade head
    Assert-LastExitCode
    if (-not $SkipTests) {
        & $Python -m pytest -q --basetemp=.test-tmp/verify-phase-2
        Assert-LastExitCode
    }
}
finally {
    Pop-Location
}

Push-Location $repoRoot
try {
    & $Python backend/scripts/export_openapi.py
    Assert-LastExitCode
    Push-Location $frontendRoot
    try {
        & .\node_modules\.bin\openapi-typescript.cmd ..\backend\openapi.json -o src\api\generated.ts
        Assert-LastExitCode
        & .\node_modules\.bin\tsc.cmd --noEmit
        Assert-LastExitCode
        & .\node_modules\.bin\vite.cmd build
        Assert-LastExitCode
    }
    finally {
        Pop-Location
    }
}
finally {
    Pop-Location
}

Write-Host "Phase 2 verification completed."
