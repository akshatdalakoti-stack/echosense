$ErrorActionPreference = "Continue"

$ProjectRoot = $PSScriptRoot
if ($ProjectRoot -eq "") {
    $ProjectRoot = (Get-Location).Path
}
Set-Location -Path $ProjectRoot

Write-Host "==========================================="
Write-Host "  EchoSense - PC Recorder Mode"
Write-Host "==========================================="

$ServerIP = "172.26.178.231"
$ServerUrl = "http://${ServerIP}:8000"

$DeviceId = $env:DEVICE_ID
if (-not $DeviceId) { $DeviceId = "PC-NODE-01" }

$Lat = $env:LAT
if (-not $Lat) { $Lat = "29.3919" }

$Lng = $env:LNG
if (-not $Lng) { $Lng = "79.4542" }

Write-Host ""
Write-Host "[1/3] Setting up Python environment and installing dependencies..."

if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "      Creating virtual environment..."
    if (Test-Path "venv") { Remove-Item -Recurse -Force venv }
    py -m venv venv
}

$venvPython = ".\venv\Scripts\python.exe"

& $venvPython -m pip install --quiet --upgrade pip setuptools wheel
& $venvPython -m pip install --quiet -r requirements.txt

Write-Host "      [OK] Dependencies ready"

Write-Host ""
Write-Host "[2/3] Starting PC audio recorder..."
Write-Host "      Server URL    : $ServerUrl"
Write-Host "      Device ID     : $DeviceId"
Write-Host "      Location      : $Lat, $Lng"

Set-Location -Path "edge"
$recorderPython = "..\venv\Scripts\python.exe"

& $recorderPython pc_recorder.py --server-url "$ServerUrl" --device-id "$DeviceId" --lat "$Lat" --lng "$Lng"

Write-Host ""
Write-Host "Recorder stopped."

