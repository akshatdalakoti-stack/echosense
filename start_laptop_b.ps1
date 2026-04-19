$ErrorActionPreference = "Continue"

$ScriptDir = $PSScriptRoot
if ($ScriptDir -eq "") { $ScriptDir = (Get-Location).Path }
Set-Location -Path $ScriptDir

# Configuration
$SERVER_URL = "http://192.168.137.1:8000"
$DEVICE_ID  = "PC-EDGE-01"
$LAT        = "29.3919"
$LNG        = "79.4542"
$CYCLE      = "20"
$DURATION   = "3"
$CONFIDENCE = "0.3"

Write-Host "==========================================="
Write-Host "EchoSense - Laptop B (Field Recorder)"
Write-Host "  Server    : $SERVER_URL"
Write-Host "  Device ID : $DEVICE_ID"
Write-Host "  Cycle     : every $CYCLE s (${DURATION}s clips)"
Write-Host "==========================================="

# [1/2] Python venv
Write-Host "`n[1/2] Setting up Python environment..."
$venvPath = ".\echosense_venv"
if (-not (Test-Path "$venvPath\Scripts\Activate.ps1")) {
    Write-Host "      Creating virtual environment at $venvPath ..."
    py -m venv $venvPath
}
$PY = "$venvPath\Scripts\python.exe"

& $PY -m pip install --quiet --upgrade pip
& $PY -m pip install --quiet requests numpy sounddevice scipy

Write-Host "      [OK] Dependencies ready"

# [2/2] Connectivity check
Write-Host "`n[2/2] Checking connectivity to server..."
try {
    $resp = Invoke-WebRequest -Uri "$SERVER_URL/" -TimeoutSec 5 -UseBasicParsing
    Write-Host "      [OK] Server is reachable (HTTP $($resp.StatusCode))"
} catch {
    Write-Host "      [WARN] Cannot reach $SERVER_URL"
    Write-Host "             Make sure Laptop A is running and you are on the hotspot."
    Write-Host "             Will retry each cycle..."
}

# List audio devices
Write-Host ""
Write-Host "Available microphones:"
& $PY -c "import sounddevice as sd`nfor i,d in enumerate(sd.query_devices()):`n    if d['max_input_channels']>0:`n        print(f'  [{i:2d}] {d[chr(34)+'name'+chr(34)]}  ({d[chr(34)+'max_input_channels'+chr(34)]} ch)')"
Write-Host ""

# Start sender
Write-Host "Starting audio sender... (Ctrl+C to stop)"
Write-Host ""

& $PY "edge\laptop_b_sender.py" `
    --server-url $SERVER_URL `
    --device-id  $DEVICE_ID `
    --lat        $LAT `
    --lng        $LNG `
    --cycle      $CYCLE `
    --duration   $DURATION `
    --confidence $CONFIDENCE
