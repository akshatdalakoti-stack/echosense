$ErrorActionPreference = "Continue"

# ─────────────────────────────────────────────────────────────────────────────
# EchoSense — Laptop B Startup Script
# Run this on the SECOND laptop (the field recorder).
# It will install minimal dependencies and start sending audio clips.
# ─────────────────────────────────────────────────────────────────────────────

$ScriptDir = $PSScriptRoot
if ($ScriptDir -eq "") { $ScriptDir = (Get-Location).Path }
Set-Location -Path $ScriptDir

# ── Configuration ─────────────────────────────────────────────────────────────
$SERVER_URL  = "http://192.168.137.1:8000"   # Laptop A's hotspot IP
$DEVICE_ID   = "PC-EDGE-01"
$LAT         = "29.3919"
$LNG         = "79.4542"
$CYCLE       = "20"          # seconds between clips
$DURATION    = "3"           # seconds to record per clip
$CONFIDENCE  = "0.3"

Write-Host "==========================================="
Write-Host "EchoSense — Laptop B (Field Recorder)"
Write-Host "  Server     : $SERVER_URL"
Write-Host "  Device ID  : $DEVICE_ID"
Write-Host "  Cycle      : every $CYCLE s (${DURATION}s clips)"
Write-Host "==========================================="

# ── Python venv ───────────────────────────────────────────────────────────────
Write-Host "`n[1/2] Setting up Python environment..."
$venvPath = ".\echosense_venv"
if (-not (Test-Path "$venvPath\Scripts\Activate.ps1")) {
    Write-Host "      Creating virtual environment at $venvPath ..."
    py -m venv $venvPath
}
$PY  = "$venvPath\Scripts\python.exe"
$PIP = "$venvPath\Scripts\pip.exe"

& $PY -m pip install --quiet --upgrade pip
& $PY -m pip install --quiet requests numpy sounddevice scipy

Write-Host "      [OK] Dependencies ready"

# ── Connectivity check ────────────────────────────────────────────────────────
Write-Host "`n[2/2] Checking connectivity to server..."
try {
    $resp = Invoke-WebRequest -Uri "$SERVER_URL/" -TimeoutSec 5 -UseBasicParsing
    Write-Host "      [OK] Server is reachable (HTTP $($resp.StatusCode))"
} catch {
    Write-Host "      [WARN] Cannot reach $SERVER_URL — check that Laptop A's server is running"
    Write-Host "             and that this laptop is connected to the hotspot."
    Write-Host "             Continuing anyway — will retry each cycle..."
}

# ── List audio devices ────────────────────────────────────────────────────────
Write-Host ""
Write-Host "Available microphones:"
& $PY -c @"
import sounddevice as sd
for i, d in enumerate(sd.query_devices()):
    if d['max_input_channels'] > 0:
        print(f'  [{i:2d}] {d[\"name\"]}  ({d[\"max_input_channels\"]} ch)')
"@
Write-Host ""

# ── Start sender ──────────────────────────────────────────────────────────────
Write-Host "Starting audio sender... (Ctrl+C to stop)"
Write-Host ""

& $PY "edge\laptop_b_sender.py" `
    --server-url  $SERVER_URL `
    --device-id   $DEVICE_ID `
    --lat         $LAT `
    --lng         $LNG `
    --cycle       $CYCLE `
    --duration    $DURATION `
    --confidence  $CONFIDENCE
