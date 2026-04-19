$ErrorActionPreference = "Continue"

$ProjectRoot = $PSScriptRoot
if ($ProjectRoot -eq "") { $ProjectRoot = (Get-Location).Path }
Set-Location -Path $ProjectRoot

# This runs the recorder on the SAME machine as the server.
# Open this in a SECOND PowerShell window after start_server.ps1 is running.

$SERVER_URL = "http://127.0.0.1:8000"
$DEVICE_ID  = "PC-EDGE-01"
$LAT        = "29.3919"
$LNG        = "79.4542"
$CYCLE      = "20"
$DURATION   = "3"
$CONFIDENCE = "0.3"

$PY = ".\venv\Scripts\python.exe"

if (-not (Test-Path $PY)) {
    Write-Host "[ERROR] venv not found. Run start_server.ps1 first."
    exit 1
}

Write-Host "==========================================="
Write-Host "EchoSense - Local Recorder (same PC)"
Write-Host "  Server    : $SERVER_URL"
Write-Host "  Device ID : $DEVICE_ID"
Write-Host "  Cycle     : every $CYCLE s (${DURATION}s clips)"
Write-Host "==========================================="

# Install sounddevice if missing
Write-Host "`nChecking audio dependencies..."
& $PY -m pip install --quiet sounddevice scipy numpy
Write-Host "  [OK] Audio deps ready"

# Check server is up
Write-Host "`nChecking server..."
try {
    $r = Invoke-WebRequest -Uri "$SERVER_URL/" -TimeoutSec 5 -UseBasicParsing
    Write-Host "  [OK] Server is up (HTTP $($resp.StatusCode))"
} catch {
    Write-Host "  [WARN] Server not responding at $SERVER_URL"
    Write-Host "         Make sure start_server.ps1 has finished and uvicorn is running."
}

# List available mics
Write-Host "`nAvailable microphones on this PC:"
& $PY -c "import sounddevice as sd; [print(f'  [{i}] {d[chr(110)+chr(97)+chr(109)+chr(101)]}') for i,d in enumerate(sd.query_devices()) if d['max_input_channels']>0]"
Write-Host ""

Write-Host "Starting recorder... (Ctrl+C to stop)"
Write-Host ""

& $PY "edge\laptop_b_sender.py" `
    --server-url $SERVER_URL `
    --device-id  $DEVICE_ID `
    --lat        $LAT `
    --lng        $LNG `
    --cycle      $CYCLE `
    --duration   $DURATION `
    --confidence $CONFIDENCE
