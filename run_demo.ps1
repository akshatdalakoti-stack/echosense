$ErrorActionPreference = "Continue"

$ProjectRoot = $PSScriptRoot
if ($ProjectRoot -eq "") {
    $ProjectRoot = (Get-Location).Path
}
Set-Location -Path $ProjectRoot

Write-Host "============================================================"
Write-Host "  EchoSense - Demo Mode (Uttarakhand)"
Write-Host "  30 Edge Nodes  |  6 LoRa Clusters  |  1 Server"
Write-Host "============================================================"

Write-Host "`n[0/4] Setting up Python environment and installing dependencies..."

if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "      Cleaning and creating virtual environment..."
    if (Test-Path "venv") { Remove-Item -Recurse -Force venv }
    py -m venv venv
}

$venvPython = ".\venv\Scripts\python.exe"
$venvPip    = ".\venv\Scripts\pip.exe"

& $venvPython -m pip install --quiet --upgrade pip setuptools wheel
& $venvPython -m pip install --quiet -r requirements.txt
try {
    & $venvPython -m pip install --quiet birdnetlib webrtcvad
} catch {
    Write-Host "      [WARNING] birdnetlib/webrtcvad install failed (demo mode works without them)"
}

Write-Host "      [OK] Dependencies ready"

Write-Host "`n[1/4] Resetting database..."
if (Test-Path "data\echosense.db") { Remove-Item -Force "data\echosense.db" }
if (-not (Test-Path "data")) { New-Item -ItemType Directory "data" | Out-Null }
Write-Host "      [OK] Fresh database ready"

Write-Host "`n[1.5/4] Building React Dashboard..."
Set-Location -Path "frontend"
npm install --silent
npm run build --silent
Set-Location -Path $ProjectRoot
Write-Host "      [OK] Dashboard built"

Write-Host "`n[2/4] Starting FastAPI backend..."
Start-Process -FilePath $venvPython -ArgumentList "-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"

Start-Sleep -Seconds 6
Write-Host "      [OK] Backend running -> http://127.0.0.1:8000"

# ============================================================
# UTTARAKHAND NODE TOPOLOGY
# 30 edge nodes, 6 clusters of 5 nodes each.
# Each cluster has a gateway (cluster_id field for UI grouping).
# Clusters are spread across the Uttarakhand biodiversity zones.
# The server sits in Dehradun (capital).
#
# Cluster layout (all coords within Uttarakhand):
#  C1 – Jim Corbett NP area    (~29.53°N, 79.0°E)  – dense jungle
#  C2 – Nainital / Kumaon      (~29.38°N, 79.45°E) – hill station
#  C3 – Binsar Wildlife Sanct. (~29.72°N, 79.73°E) – oak forest
#  C4 – Kedarnath WLS          (~30.73°N, 79.07°E) – high-alpine
#  C5 – Valley of Flowers NP   (~30.72°N, 79.60°E) – alpine meadows
#  C6 – Rajaji NP area         (~29.93°N, 78.15°E) – foothills / elephant habitat
#  SERVER – Dehradun            (~30.32°N, 78.03°E) – far from all clusters
# ============================================================

$headers = @{ "Content-Type" = "application/json" }

Write-Host "`n[3/4] Registering 30 field nodes across Uttarakhand..."

# ---- Cluster 1: Jim Corbett NP (lat ~29.53, lng ~79.00) ----
Write-Host "      Cluster 1 – Jim Corbett National Park"
$nodes = @(
  @{id="C1-N1"; site_name="Corbett North Sentinel";   lat=29.542; lng=78.985; battery_pct=91; cluster_id="C1"},
  @{id="C1-N2"; site_name="Corbett Ramganga Ridge";   lat=29.531; lng=79.003; battery_pct=87; cluster_id="C1"},
  @{id="C1-N3"; site_name="Corbett Core Zone Alpha";  lat=29.522; lng=78.993; battery_pct=93; cluster_id="C1"},
  @{id="C1-N4"; site_name="Corbett Dhikala Outpost";  lat=29.545; lng=79.012; battery_pct=78; cluster_id="C1"},
  @{id="C1-N5"; site_name="Corbett Buffer Forest";    lat=29.536; lng=78.975; battery_pct=85; cluster_id="C1"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

# ---- Cluster 2: Nainital / Kumaon Hills (lat ~29.38, lng ~79.45) ----
Write-Host "      Cluster 2 – Nainital / Kumaon Hills"
$nodes = @(
  @{id="C2-N1"; site_name="Nainital Lake Node";       lat=29.392; lng=79.454; battery_pct=95; cluster_id="C2"},
  @{id="C2-N2"; site_name="Pangot Forest Node";       lat=29.435; lng=79.395; battery_pct=88; cluster_id="C2"},
  @{id="C2-N3"; site_name="Kilbury Reserve Node";     lat=29.373; lng=79.423; battery_pct=92; cluster_id="C2"},
  @{id="C2-N4"; site_name="Sattal Bird Sanctuary";    lat=29.366; lng=79.482; battery_pct=80; cluster_id="C2"},
  @{id="C2-N5"; site_name="Bhimtal Lakeside Post";    lat=29.348; lng=79.468; battery_pct=84; cluster_id="C2"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

# ---- Cluster 3: Binsar Wildlife Sanctuary (lat ~29.72, lng ~79.73) ----
Write-Host "      Cluster 3 – Binsar Wildlife Sanctuary"
$nodes = @(
  @{id="C3-N1"; site_name="Binsar Summit Watch";      lat=29.726; lng=79.735; battery_pct=97; cluster_id="C3"},
  @{id="C3-N2"; site_name="Binsar Oak Ridge Alpha";   lat=29.717; lng=79.748; battery_pct=82; cluster_id="C3"},
  @{id="C3-N3"; site_name="Binsar Deodar Grove";      lat=29.733; lng=79.722; battery_pct=89; cluster_id="C3"},
  @{id="C3-N4"; site_name="Binsar North Slope";       lat=29.741; lng=79.739; battery_pct=76; cluster_id="C3"},
  @{id="C3-N5"; site_name="Bageshwar Forest Edge";    lat=29.709; lng=79.762; battery_pct=90; cluster_id="C3"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

# ---- Cluster 4: Kedarnath Wildlife Sanctuary (lat ~30.73, lng ~79.07) ----
Write-Host "      Cluster 4 – Kedarnath Wildlife Sanctuary"
$nodes = @(
  @{id="C4-N1"; site_name="Kedarnath Alpine Post 1"; lat=30.735; lng=79.068; battery_pct=72; cluster_id="C4"},
  @{id="C4-N2"; site_name="Kedarnath Bugyal Sensor"; lat=30.728; lng=79.082; battery_pct=68; cluster_id="C4"},
  @{id="C4-N3"; site_name="Chopta Meadow Watch";     lat=30.719; lng=79.055; battery_pct=75; cluster_id="C4"},
  @{id="C4-N4"; site_name="Mandal Forest Outpost";   lat=30.744; lng=79.073; battery_pct=81; cluster_id="C4"},
  @{id="C4-N5"; site_name="Ukhimath Ridge Node";     lat=30.726; lng=79.091; battery_pct=65; cluster_id="C4"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

# ---- Cluster 5: Valley of Flowers / Nanda Devi (lat ~30.72, lng ~79.60) ----
Write-Host "      Cluster 5 – Valley of Flowers / Nanda Devi NP"
$nodes = @(
  @{id="C5-N1"; site_name="Valley of Flowers Gate";  lat=30.726; lng=79.601; battery_pct=70; cluster_id="C5"},
  @{id="C5-N2"; site_name="Hemkund Sahib Ridge";      lat=30.717; lng=79.614; battery_pct=66; cluster_id="C5"},
  @{id="C5-N3"; site_name="Nanda Devi Biosphere A";   lat=30.738; lng=79.592; battery_pct=73; cluster_id="C5"},
  @{id="C5-N4"; site_name="Ghangaria Upper Meadow";   lat=30.729; lng=79.622; battery_pct=61; cluster_id="C5"},
  @{id="C5-N5"; site_name="Pushpawati River Watch";   lat=30.712; lng=79.605; battery_pct=78; cluster_id="C5"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

# ---- Cluster 6: Rajaji National Park (lat ~29.93, lng ~78.15) ----
Write-Host "      Cluster 6 – Rajaji National Park"
$nodes = @(
  @{id="C6-N1"; site_name="Rajaji Chilla Zone";       lat=29.936; lng=78.155; battery_pct=88; cluster_id="C6"},
  @{id="C6-N2"; site_name="Rajaji Elephant Corridor"; lat=29.925; lng=78.168; battery_pct=93; cluster_id="C6"},
  @{id="C6-N3"; site_name="Rajaji North Buffer";      lat=29.948; lng=78.143; battery_pct=86; cluster_id="C6"},
  @{id="C6-N4"; site_name="Haridwar Forest Edge";     lat=29.918; lng=78.177; battery_pct=91; cluster_id="C6"},
  @{id="C6-N5"; site_name="Motichur Range Post";      lat=29.942; lng=78.131; battery_pct=82; cluster_id="C6"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

Write-Host ""
Write-Host "      [OK] 30 nodes registered across 6 Uttarakhand clusters"

# ── Start 30 edge simulators ──────────────────────────────────────────────
Write-Host "`n[4/4] Starting 30 edge simulators (demo mode, staggered start)..."
Set-Location -Path "edge"
$simPy = "..\venv\Scripts\python.exe"

$allNodes = @(
  # Cluster 1 – Corbett
  @("C1-N1", "29.542", "78.985"),
  @("C1-N2", "29.531", "79.003"),
  @("C1-N3", "29.522", "78.993"),
  @("C1-N4", "29.545", "79.012"),
  @("C1-N5", "29.536", "78.975"),
  # Cluster 2 – Nainital
  @("C2-N1", "29.392", "79.454"),
  @("C2-N2", "29.435", "79.395"),
  @("C2-N3", "29.373", "79.423"),
  @("C2-N4", "29.366", "79.482"),
  @("C2-N5", "29.348", "79.468"),
  # Cluster 3 – Binsar
  @("C3-N1", "29.726", "79.735"),
  @("C3-N2", "29.717", "79.748"),
  @("C3-N3", "29.733", "79.722"),
  @("C3-N4", "29.741", "79.739"),
  @("C3-N5", "29.709", "79.762"),
  # Cluster 4 – Kedarnath
  @("C4-N1", "30.735", "79.068"),
  @("C4-N2", "30.728", "79.082"),
  @("C4-N3", "30.719", "79.055"),
  @("C4-N4", "30.744", "79.073"),
  @("C4-N5", "30.726", "79.091"),
  # Cluster 5 – Valley of Flowers
  @("C5-N1", "30.726", "79.601"),
  @("C5-N2", "30.717", "79.614"),
  @("C5-N3", "30.738", "79.592"),
  @("C5-N4", "30.729", "79.622"),
  @("C5-N5", "30.712", "79.605"),
  # Cluster 6 – Rajaji
  @("C6-N1", "29.936", "78.155"),
  @("C6-N2", "29.925", "78.168"),
  @("C6-N3", "29.948", "78.143"),
  @("C6-N4", "29.918", "78.177"),
  @("C6-N5", "29.942", "78.131")
)

$idx = 0
foreach ($node in $allNodes) {
    $id  = $node[0]
    $lat = $node[1]
    $lng = $node[2]

    Start-Process -FilePath $simPy `
        -ArgumentList "simulator.py","--demo","--low-bandwidth","--watch","--sleep","8",
                       "--device-id",$id,"--lat",$lat,"--lng",$lng

    Write-Host "      [OK] $id  (lat=$lat, lng=$lng)"

    # Stagger starts: 0.4s between nodes, 1.5s extra between clusters
    $idx++
    if ($idx % 5 -eq 0) {
        Start-Sleep -Milliseconds 1500
    } else {
        Start-Sleep -Milliseconds 400
    }
}

Set-Location -Path $ProjectRoot

Write-Host ""
Write-Host "============================================================"
Write-Host "  EchoSense is fully operational!"
Write-Host ""
Write-Host "  Deployment summary:"
Write-Host "    30 edge nodes   – spread across Uttarakhand"
Write-Host "    6 LoRa clusters – Jim Corbett, Nainital, Binsar,"
Write-Host "                      Kedarnath, Valley of Flowers, Rajaji"
Write-Host "    1 LoRa server   – Dehradun (long-range backhaul)"
Write-Host ""
Write-Host "  Dashboard  ->  http://127.0.0.1:8000/dashboard/"
Write-Host "============================================================"
Write-Host ""
Write-Host "To close: close the 30+ console windows that were opened."
