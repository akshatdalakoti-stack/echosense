$ErrorActionPreference = "Continue"

$ProjectRoot = $PSScriptRoot
if ($ProjectRoot -eq "") { $ProjectRoot = (Get-Location).Path }
Set-Location -Path $ProjectRoot

$SERVER_PORT = "8000"
$DASHBOARD   = "http://127.0.0.1:$SERVER_PORT/dashboard/"
$PY          = ".\venv\Scripts\python.exe"

Write-Host "==========================================="
Write-Host "EchoSense LIVE - Full Stack Launcher"
Write-Host "==========================================="

# ── [1/5] Python venv + deps ──────────────────────────────────────────────────
Write-Host "`n[1/5] Python environment..."
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "      Creating venv..."
    if (Test-Path "venv") { Remove-Item -Recurse -Force venv }
    py -m venv venv
}

& $PY -m pip install --quiet --upgrade pip setuptools wheel
& $PY -m pip install --quiet -r requirements.txt

try   { & $PY -m pip install --quiet birdnetlib }
catch { Write-Host "      [WARN] birdnetlib not installed" }

& $PY -m pip install --quiet sounddevice scipy numpy 2>&1 | Out-Null
Write-Host "      [OK] Dependencies ready"

# ── [2/5] Reset database ──────────────────────────────────────────────────────
Write-Host "`n[2/5] Resetting database..."
if (Test-Path "data\echosense.db") { Remove-Item -Force "data\echosense.db" }
if (-not (Test-Path "data"))        { New-Item -ItemType Directory "data"       | Out-Null }
if (-not (Test-Path "data\clips"))  { New-Item -ItemType Directory "data\clips" | Out-Null }
Write-Host "      [OK] Fresh DB ready"

# ── [3/5] Build React dashboard ───────────────────────────────────────────────
Write-Host "`n[3/5] Building dashboard..."
Set-Location -Path "frontend"
npm install --silent 2>&1 | Out-Null
npm run build --silent 2>&1 | Out-Null
Set-Location -Path $ProjectRoot
Write-Host "      [OK] Dashboard built"

# ── [4/5] Start server in its own window ─────────────────────────────────────
Write-Host "`n[4/5] Starting FastAPI server..."
$serverArgs = "-m uvicorn backend.main:app --host 0.0.0.0 --port $SERVER_PORT"
Start-Process -FilePath $PY `
    -ArgumentList ($serverArgs -split " ") `
    -WindowStyle Normal

# Poll until server responds (max 30s)
Write-Host "      Waiting for server..."
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:$SERVER_PORT/" `
            -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
        $ready = $true
        break
    } catch {}
}

if ($ready) {
    Write-Host "      [OK] Server is up!"
} else {
    Write-Host "      [WARN] Server did not respond in 30s - continuing anyway"
}

# Register devices
Write-Host "      Registering edge nodes..."
$headers = @{ "Content-Type" = "application/json" }
$nodes = @(
    @{id="PC-EDGE-01"; site_name="Local Mic Node";      lat=29.3919; lng=79.4542; battery_pct=100},
    @{id="E-NK";       site_name="Nainital Lake Node";   lat=29.3919; lng=79.4542; battery_pct=95},
    @{id="E-PG";       site_name="Pangot Forest Node";   lat=29.4351; lng=79.3951; battery_pct=88},
    @{id="E-KB";       site_name="Kilbury Reserve Node"; lat=29.3726; lng=79.4231; battery_pct=92}
)
foreach ($n in $nodes) {
    try {
        Invoke-RestMethod -Uri "http://127.0.0.1:$SERVER_PORT/api/devices" `
            -Method POST -Headers $headers -Body ($n | ConvertTo-Json -Compress) | Out-Null
        Write-Host "        [OK] $($n.id)"
    } catch {}
}

# ── [5/5] Start recorder in its own window ────────────────────────────────────
Write-Host "`n[5/5] Starting mic recorder..."
$recorderScript = Join-Path $ProjectRoot "edge\laptop_b_sender.py"
$recorderArgs   = "$recorderScript --server-url http://127.0.0.1:$SERVER_PORT --device-id PC-EDGE-01 --lat 29.3919 --lng 79.4542 --cycle 20 --duration 3 --confidence 0.3"
Start-Process -FilePath $PY `
    -ArgumentList ($recorderArgs -split " ") `
    -WindowStyle Normal
Write-Host "      [OK] Recorder running (3s clips every 20s)"

# ── Open dashboard in browser ─────────────────────────────────────────────────
Start-Sleep -Seconds 2
Write-Host "`nOpening dashboard -> $DASHBOARD"
Start-Process $DASHBOARD

Write-Host ""
Write-Host "==========================================="
Write-Host "  EchoSense is LIVE"
Write-Host "  Dashboard : $DASHBOARD"
Write-Host ""
Write-Host "  Close the two console windows to stop."
Write-Host "==========================================="
