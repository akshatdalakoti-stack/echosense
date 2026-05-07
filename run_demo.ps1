$ErrorActionPreference = "Continue"

$ProjectRoot = $PSScriptRoot
if ($ProjectRoot -eq "") {
    $ProjectRoot = (Get-Location).Path
}
Set-Location -Path $ProjectRoot

Write-Host "============================================================"
Write-Host "  EchoSense - Demo Mode (Uttarakhand)"
Write-Host "  30 Edge Nodes  |  3 LoRa Clusters  |  1 Server"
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

# Write-Host "`n[1.5/4] Building React Dashboard..."
# Set-Location -Path "frontend"
# npm install --silent
# npm run build --silent
# Set-Location -Path $ProjectRoot
# Write-Host "      [OK] Dashboard built"

Write-Host "`n[2/4] Starting FastAPI backend..."
Start-Process -FilePath $venvPython -ArgumentList "-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"

Start-Sleep -Seconds 6
Write-Host "      [OK] Backend running -> http://127.0.0.1:8000"

# ============================================================
# UTTARAKHAND NODE TOPOLOGY
# 30 edge nodes, 3 clusters of 10 nodes each.
# Each cluster has a gateway (cluster_id field for UI grouping).
# Clusters are spread across the Uttarakhand biodiversity zones.
# The server sits in Dehradun (capital).
#
# Cluster layout (all coords within Uttarakhand):
#  C1 - Jim Corbett NP area    (~29.53 N, 79.0 E)  - dense jungle
#  C2 - Nainital / Kumaon      (~29.38 N, 79.45 E) - hill station
#  C3 - Binsar Wildlife Sanct. (~29.72 N, 79.73 E) - oak forest
#  SERVER - Dehradun            (~30.32 N, 78.03 E) - far from all clusters
# ============================================================

$headers = @{ "Content-Type" = "application/json" }

Write-Host "`n[3/4] Registering 30 field nodes across Uttarakhand..."

# ---- Cluster 1: Jim Corbett NP (lat ~29.53, lng ~79.00) ----
Write-Host "      Cluster 1 - Jim Corbett National Park"
$nodes = @(
  @{id="C1-N1"; site_name="Corbett North Sentinel";   lat=29.542; lng=78.985; battery_pct=91; cluster_id="C1"},
  @{id="C1-N2"; site_name="Corbett Ramganga Ridge";   lat=29.531; lng=79.003; battery_pct=87; cluster_id="C1"},
  @{id="C1-N3"; site_name="Corbett Core Zone Alpha";  lat=29.522; lng=78.993; battery_pct=93; cluster_id="C1"},
  @{id="C1-N4"; site_name="Corbett Dhikala Outpost";  lat=29.545; lng=79.012; battery_pct=78; cluster_id="C1"},
  @{id="C1-N5"; site_name="Corbett Buffer Forest";    lat=29.536; lng=78.975; battery_pct=85; cluster_id="C1"},
  @{id="C1-N6"; site_name="Corbett Kanda Ridge";      lat=29.550; lng=78.990; battery_pct=89; cluster_id="C1"},
  @{id="C1-N7"; site_name="Corbett Mandal Valley";    lat=29.520; lng=79.010; battery_pct=94; cluster_id="C1"},
  @{id="C1-N8"; site_name="Corbett Sarpduli";         lat=29.535; lng=78.980; battery_pct=82; cluster_id="C1"},
  @{id="C1-N9"; site_name="Corbett Jhirna Edge";      lat=29.540; lng=79.005; battery_pct=79; cluster_id="C1"},
  @{id="C1-N10"; site_name="Corbett Bijrani Path";    lat=29.525; lng=78.985; battery_pct=88; cluster_id="C1"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

# ---- Cluster 2: Nainital / Kumaon Hills (lat ~29.38, lng ~79.45) ----
Write-Host "      Cluster 2 - Nainital / Kumaon Hills"
$nodes = @(
  @{id="C2-N1"; site_name="Nainital Lake Node";       lat=29.392; lng=79.454; battery_pct=95; cluster_id="C2"},
  @{id="C2-N2"; site_name="Pangot Forest Node";       lat=29.435; lng=79.395; battery_pct=88; cluster_id="C2"},
  @{id="C2-N3"; site_name="Kilbury Reserve Node";     lat=29.373; lng=79.423; battery_pct=92; cluster_id="C2"},
  @{id="C2-N4"; site_name="Sattal Bird Sanctuary";    lat=29.366; lng=79.482; battery_pct=80; cluster_id="C2"},
  @{id="C2-N5"; site_name="Bhimtal Lakeside Post";    lat=29.348; lng=79.468; battery_pct=84; cluster_id="C2"},
  @{id="C2-N6"; site_name="Nainital High Altitude";   lat=29.400; lng=79.460; battery_pct=91; cluster_id="C2"},
  @{id="C2-N7"; site_name="Pangot Deep Woods";        lat=29.440; lng=79.380; battery_pct=85; cluster_id="C2"},
  @{id="C2-N8"; site_name="Kilbury Edge";             lat=29.380; lng=79.430; battery_pct=89; cluster_id="C2"},
  @{id="C2-N9"; site_name="Sattal Outer Ring";        lat=29.370; lng=79.490; battery_pct=77; cluster_id="C2"},
  @{id="C2-N10"; site_name="Bhimtal North Shore";     lat=29.355; lng=79.475; battery_pct=83; cluster_id="C2"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

# ---- Cluster 3: Binsar Wildlife Sanctuary (lat ~29.72, lng ~79.73) ----
Write-Host "      Cluster 3 - Binsar Wildlife Sanctuary"
$nodes = @(
  @{id="C3-N1"; site_name="Binsar Summit Watch";      lat=29.726; lng=79.735; battery_pct=97; cluster_id="C3"},
  @{id="C3-N2"; site_name="Binsar Oak Ridge Alpha";   lat=29.717; lng=79.748; battery_pct=82; cluster_id="C3"},
  @{id="C3-N3"; site_name="Binsar Deodar Grove";      lat=29.733; lng=79.722; battery_pct=89; cluster_id="C3"},
  @{id="C3-N4"; site_name="Binsar North Slope";       lat=29.741; lng=79.739; battery_pct=76; cluster_id="C3"},
  @{id="C3-N5"; site_name="Bageshwar Forest Edge";    lat=29.709; lng=79.762; battery_pct=90; cluster_id="C3"},
  @{id="C3-N6"; site_name="Binsar Zero Point";        lat=29.730; lng=79.740; battery_pct=94; cluster_id="C3"},
  @{id="C3-N7"; site_name="Binsar Valley Drop";       lat=29.710; lng=79.750; battery_pct=85; cluster_id="C3"},
  @{id="C3-N8"; site_name="Binsar Dense Canopy";      lat=29.725; lng=79.725; battery_pct=88; cluster_id="C3"},
  @{id="C3-N9"; site_name="Binsar East Trail";        lat=29.735; lng=79.745; battery_pct=79; cluster_id="C3"},
  @{id="C3-N10"; site_name="Bageshwar Outskirts";     lat=29.715; lng=79.765; battery_pct=91; cluster_id="C3"}
)
foreach ($n in $nodes) {
    $body = $n | ConvertTo-Json -Compress
    try { Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/devices" -Method POST -Headers $headers -Body $body | Out-Null } catch {}
    Write-Host "        [OK] $($n.id)  $($n.site_name)"
}

Write-Host ""
Write-Host "      [OK] 30 nodes registered across 3 Uttarakhand clusters"

# -- Start 30 edge simulators ----------------------------------------------
Write-Host "`n[4/4] Starting 30 edge simulators (demo mode, staggered start)..."
Set-Location -Path "edge"
$simPy = "..\venv\Scripts\python.exe"

$allNodes = @(
  # Cluster 1 - Corbett
  @("C1-N1", "29.542", "78.985"),
  @("C1-N2", "29.531", "79.003"),
  @("C1-N3", "29.522", "78.993"),
  @("C1-N4", "29.545", "79.012"),
  @("C1-N5", "29.536", "78.975"),
  @("C1-N6", "29.550", "78.990"),
  @("C1-N7", "29.520", "79.010"),
  @("C1-N8", "29.535", "78.980"),
  @("C1-N9", "29.540", "79.005"),
  @("C1-N10", "29.525", "78.985"),
  # Cluster 2 - Nainital
  @("C2-N1", "29.392", "79.454"),
  @("C2-N2", "29.435", "79.395"),
  @("C2-N3", "29.373", "79.423"),
  @("C2-N4", "29.366", "79.482"),
  @("C2-N5", "29.348", "79.468"),
  @("C2-N6", "29.400", "79.460"),
  @("C2-N7", "29.440", "79.380"),
  @("C2-N8", "29.380", "79.430"),
  @("C2-N9", "29.370", "79.490"),
  @("C2-N10", "29.355", "79.475"),
  # Cluster 3 - Binsar
  @("C3-N1", "29.726", "79.735"),
  @("C3-N2", "29.717", "79.748"),
  @("C3-N3", "29.733", "79.722"),
  @("C3-N4", "29.741", "79.739"),
  @("C3-N5", "29.709", "79.762"),
  @("C3-N6", "29.730", "79.740"),
  @("C3-N7", "29.710", "79.750"),
  @("C3-N8", "29.725", "79.725"),
  @("C3-N9", "29.735", "79.745"),
  @("C3-N10", "29.715", "79.765")
)

$idx = 0
foreach ($node in $allNodes) {
    $id  = $node[0]
    $lat = $node[1]
    $lng = $node[2]

    Start-Process -FilePath $simPy `
        -ArgumentList "simulator.py","--demo","--low-bandwidth","--watch","--sleep","8",`
                       "--device-id",$id,"--lat",$lat,"--lng",$lng

    Write-Host "      [OK] $id  (lat=$lat, lng=$lng)"

    # Stagger starts: 0.4s between nodes, 1.5s extra between clusters
    $idx++
    if ($idx % 10 -eq 0) {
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
Write-Host "    30 edge nodes   - spread across Uttarakhand"
Write-Host "    3 LoRa clusters - Jim Corbett, Nainital, Binsar"
Write-Host "    1 LoRa server   - Dehradun (long-range backhaul)"
Write-Host ""
Write-Host "  Dashboard  ->  http://127.0.0.1:8000/dashboard/"
Write-Host "============================================================"
Write-Host ""
Write-Host "To close: close the 30+ console windows that were opened."
