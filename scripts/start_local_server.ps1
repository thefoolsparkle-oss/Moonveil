param(
    [string]$Python = "python",
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $repoRoot "backend"

function Resolve-H264Runtime {
    $wingetRoot = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    if (Test-Path $wingetRoot) {
        $build = Get-ChildItem -Path $wingetRoot -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
        if ($build) {
            $ffmpeg = Join-Path $build.FullName "bin\ffmpeg.exe"
            $ffprobe = Join-Path $build.FullName "bin\ffprobe.exe"
            if ((Test-Path $ffmpeg) -and (Test-Path $ffprobe)) { return @{ Ffmpeg = $ffmpeg; Ffprobe = $ffprobe } }
        }
    }
    $ffmpegCommand = Get-Command ffmpeg -ErrorAction SilentlyContinue
    $ffprobeCommand = Get-Command ffprobe -ErrorAction SilentlyContinue
    if ($ffmpegCommand -and $ffprobeCommand) {
        return @{ Ffmpeg = $ffmpegCommand.Source; Ffprobe = $ffprobeCommand.Source }
    }
    throw "A full FFmpeg build with ffmpeg.exe and ffprobe.exe is required. Install/configure one, then run this script again."
}

function Resolve-PythonRuntime {
    if (Test-Path -LiteralPath $Python -PathType Leaf) { return (Resolve-Path -LiteralPath $Python).Path }
    $installedRoot = Join-Path $env:LOCALAPPDATA "Programs\Python"
    if (Test-Path $installedRoot) {
        $installed = Get-ChildItem -Path $installedRoot -Directory -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending |
            ForEach-Object { Join-Path $_.FullName "python.exe" } |
            Where-Object { Test-Path $_ } |
            Select-Object -First 1
        if ($installed) { return $installed }
    }
    $pythonCommand = Get-Command $Python -ErrorAction SilentlyContinue
    if ($pythonCommand) { return $pythonCommand.Source }
    throw "Python was not found. Install Python 3.11+ or pass -Python <path-to-python.exe>."
}

$runtime = Resolve-H264Runtime
$pythonRuntime = Resolve-PythonRuntime
$encoders = & $runtime.Ffmpeg -hide_banner -encoders 2>&1
if (($encoders -join "`n") -notmatch "libx264") { throw "The resolved FFmpeg runtime does not provide libx264." }
$env:MOONVEIL_FFMPEG_PATH = $runtime.Ffmpeg
$env:MOONVEIL_FFPROBE_PATH = $runtime.Ffprobe
Write-Host "FFmpeg: $($env:MOONVEIL_FFMPEG_PATH)"
Write-Host "FFprobe: $($env:MOONVEIL_FFPROBE_PATH)"
Write-Host "H.264 encoder: libx264"
Write-Host "Python: $pythonRuntime"
if ($CheckOnly) { return }

Push-Location $backendRoot
try {
    $env:PYTHONPATH = "."
    & $pythonRuntime -m uvicorn app.main:app --reload
}
finally { Pop-Location }
