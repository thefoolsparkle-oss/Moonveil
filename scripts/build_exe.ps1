param(
    [string]$Python = "C:\Users\Yue\AppData\Local\Programs\Python\Python314\python.exe"
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    & $Python -m PyInstaller --noconfirm --clean --onefile --windowed --name Moonveil --distpath $repoRoot --workpath "$env:TEMP\moonveil-pyinstaller" --specpath "$env:TEMP\moonveil-pyinstaller" "$PSScriptRoot\moonveil_launcher.py"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }
    Write-Host "Created $repoRoot\Moonveil.exe"
}
finally {
    Pop-Location
}
