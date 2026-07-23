param(
    [switch]$SkipTests,
    [switch]$RequireFfprobe,
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $repoRoot "backend"
$frontendRoot = Join-Path $repoRoot "frontend"
$env:RUFF_CACHE_DIR = Join-Path $env:TEMP "moonveil-ruff-cache"
$env:MOONVEIL_ENABLE_REAL_PROVIDERS = "false"
$env:MOONVEIL_RUN_LIVE_PROVIDER_TESTS = "false"

function Resolve-FFprobe {
    $command = Get-Command ffprobe -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    $wingetRoot = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages\BtbN.FFmpeg.LGPL_Microsoft.Winget.Source_8wekyb3d8bbwe"
    if (Test-Path $wingetRoot) {
        $candidate = Get-ChildItem -Path $wingetRoot -Recurse -Filter ffprobe.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
        if ($candidate) { return $candidate }
    }
    return $null
}

function Assert-LastExitCode { if ($LASTEXITCODE -ne 0) { throw "Verification command failed with exit code $LASTEXITCODE." } }

$resolvedFfprobe = Resolve-FFprobe
if (-not $resolvedFfprobe) {
    $message = "ffprobe is unavailable: real provider video persistence is intentionally disabled; /ready reports this state."
    if ($RequireFfprobe) { throw $message }
    Write-Warning $message
}
else {
    $env:MOONVEIL_FFPROBE_PATH = $resolvedFfprobe
    Write-Host "ffprobe: $resolvedFfprobe"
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
        & $Python -m pytest -q -p no:cacheprovider --basetemp=.test-tmp/verify-phase-3a
        Assert-LastExitCode
    }
}
finally { Pop-Location }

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
    finally { Pop-Location }
}
finally { Pop-Location }

Write-Host "Phase 3A offline verification completed. No live provider test was run."
