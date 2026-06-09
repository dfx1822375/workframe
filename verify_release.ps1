$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

Write-Host "Workframe release verification"
Write-Host "=============================="

Write-Host ""
Write-Host "[1/4] Checking Python syntax..."
python -m compileall -q src tests

Write-Host ""
Write-Host "[2/4] Running pytest..."
python -m pytest

Write-Host ""
Write-Host "[3/4] Running self-check..."
$selfCheck = python -m workframe.entry --self-check
$selfCheck | Write-Host
if ($selfCheck -match "=missing") {
  throw "Self-check found missing runtime dependencies. Install project dependencies before building."
}

Write-Host ""
Write-Host "[4/4] Checking PyInstaller availability..."
$pyinstallerCheck = python -m pip show pyinstaller 2>$null
if (-not $pyinstallerCheck) {
  throw "PyInstaller is not installed in the current environment. Install it with: python -m pip install pyinstaller==5.13.2"
}

Write-Host ""
Write-Host "Release verification passed. You can now run .\\build_exe.ps1"
