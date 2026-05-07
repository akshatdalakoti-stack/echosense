$ErrorActionPreference = "Continue"

$ProjectRoot = $PSScriptRoot
if ($ProjectRoot -eq "") {
    $ProjectRoot = (Get-Location).Path
}
Set-Location -Path $ProjectRoot

Write-Host "==========================================="
Write-Host "  EchoSense - Server Mode"
Write-Host "==========================================="

Write-Host ""
Write-Host "[1/2] Setting up Python environment and installing dependencies..."

if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "      Creating virtual environment..."
    if (Test-Path "venv") { Remove-Item -Recurse -Force venv }
    py -m venv venv
}

$venvPython = ".\venv\Scripts\python.exe"

& $venvPython -m pip install --quiet --upgrade pip setuptools wheel
& $venvPython -m pip install --quiet -r requirements.txt

Write-Host "      [OK] Dependencies ready"

if ($env:RESET_DB -eq "1") {
    Write-Host ""
    Write-Host "[1.5/2] Resetting database..."
    if (Test-Path "data\echosense.db") { Remove-Item -Force "data\echosense.db" }
    if (-not (Test-Path "data")) { New-Item -ItemType Directory "data" | Out-Null }
    Write-Host "      [OK] Fresh database ready"
}

Write-Host ""
Write-Host "[2/2] Starting FastAPI backend server..."
& $venvPython -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
