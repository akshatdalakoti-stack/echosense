$ErrorActionPreference = "Continue"

$ProjectRoot = $PSScriptRoot
if ($ProjectRoot -eq "") { $ProjectRoot = (Get-Location).Path }
Set-Location -Path $ProjectRoot

$SERVER_HOST = "192.168.137.1"   # This PC's hotspot IP — Laptop B connects here
$SERVER_PORT = "8000"

Write-Host "==========================================="
Write-Host "EchoSense — Laptop A (Server + BirdNET)"
Write-Host "  Hotspot IP : $SERVER_HOST"
Write-Host "  Port       : $SERVER_PORT"
Write-Host "==========================================="

# ── 0. Python venv ────────────────────────────────────────────────────────────
Write-Host "`n[1/5] Setting up Python environment..."
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "      Creating virtual environment..."
    if (Test-Path "venv") { Remove-Item -Recurse -Force venv }
    py -m venv venv
}
$PY  = ".\venv\Scripts\python.exe"
$PIP = ".\venv\Scripts\pip.exe"

& $PY -m pip install --quiet --upgrade pip setuptools wheel
& $PY -m pip install --quiet -r requirements.txt

# BirdNET (server-side inference)
try {
    & $PY -m pip install --quiet birdnetlib
    Write-Host "      [OK] birdnetlib installed"
} catch {
    Write-Host "      [WARN] birdnetlib install failed — BirdNET inference will be skipped"
}

# sounddevice (only needed if also recording on this PC)
try {
    & $PY -m pip install --quiet sounddevice scipy
} catch {}

Write-Host "      [OK] Dependencies ready"

# ── 1. Reset database ─────────────────────────────────────────────────────────
Write-Host "`n[2/5] Resetting database (fresh start)..."
if (Test-Path "data\echosense.db") { Remove-Item -Force "data\echosense.db" }
if (-not (Test-Path "data"))        { New-Item -ItemType Directory "data" | Out-Null }
if (-not (Test-Path "data\clips"))  { New-Item -ItemType Directory "data\clips" | Out-Null }
Write-Host "      [OK] Fresh database ready"

# ── 2. Build React dashboard ──────────────────────────────────────────────────
Write-Host "`n[3/5] Building React dashboard..."
Set-Location -Path "frontend"
npm install --silent 2>&1 | Out-Null
npm run build --silent 2>&1 | Out-Null
Set-Location -Path $ProjectRoot
Write-Host "      [OK] Dashboard built"

# ── 3. Start FastAPI (listen on all interfaces so Laptop B can reach it) ──────
Write-Host "`n[4/5] Starting FastAPI backend on 0.0.0.0:$SERVER_PORT ..."
Start-Process -FilePath $PY `
    -ArgumentList "-m","uvicorn","backend.main:app","--host","0.0.0.0","--port",$SERVER_PORT `
    -WindowStyle Normal
Start-Sleep -Seconds 6
Write-Host "      [OK] Backend running"

# ── 4. Register default edge node (Laptop B) ──────────────────────────────────
Write-Host "`n[5/5] Registering edge nodes..."
$headers = @{ "Content-Type" = "application/json" }

$devices = @(
    @{id="PC-EDGE-01"; site_name="Laptop B Field Node"; lat=29.3919; lng=79.4542; battery_pct=100},
    @{id="E-NK";       site_name="Nainital Lake Node";  lat=29.3919; lng=79.4542; battery_pct=95},
    @{id="E-PG";       site_name="Pangot Forest Node";  lat=29.4351; lng=79.3951; battery_pct=88},
    @{id="E-KB";       site_name="Kilbury Reserve Node";lat=29.3726; lng=79.4231; battery_pct=92}
)

foreach ($d in $devices) {
    try {
        $body = $d | ConvertTo-Json -Compress
        Invoke-RestMethod -Uri "http://127.0.0.1:$SERVER_PORT/api/devices" `
            -Method POST -Headers $headers -Body $body | Out-Null
        Write-Host "      [OK] $($d.id)  $($d.site_name)"
    } catch {
        Write-Host "      [WARN] Could not register $($d.id) — $($_.Exception.Message)"
    }
}

# ── Done ──────────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "==========================================="
Write-Host "  EchoSense Server is LIVE"
Write-Host ""
Write-Host "  Dashboard  ->  http://${SERVER_HOST}:${SERVER_PORT}/dashboard/"
Write-Host "  API docs   ->  http://${SERVER_HOST}:${SERVER_PORT}/docs"
Write-Host ""
Write-Host "  Tell Laptop B to run:"
Write-Host "    python edge\laptop_b_sender.py --server-url http://${SERVER_HOST}:${SERVER_PORT}"
Write-Host "==========================================="
Write-Host ""
Write-Host "Press Ctrl+C in the uvicorn window to stop the server."
