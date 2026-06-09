$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

Write-Host "Building Workframe single-file executable..."

$pyinstallerCheck = python -m pip show pyinstaller 2>$null
if (-not $pyinstallerCheck) {
  throw "PyInstaller is not installed in the current environment. Please install a compatible version first, for example: pip install pyinstaller==5.13.2"
}

pyinstaller `
  --clean `
  --noconfirm `
  --name workframe `
  --onefile `
  --paths src `
  run_workframe.py

Write-Host ""
Write-Host "Build complete. Executable: dist\\workframe.exe"
