#!/bin/bash
# =============================================================================
#  EchoSense — PC Recorder Mode (Laptop 1)
#  Records audio from built-in microphone, applies VAD, and sends to backend
#  =============================================================================

set -euo pipefail
trap "kill 0" EXIT

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

echo "==========================================="
echo "🦉  EchoSense — PC Recorder Mode"
echo "==========================================="

# ── Configuration ─────────────────────────────────────────────────────────────
SERVER_URL="${SERVER_URL:-http://127.0.0.1:8000}"
DEVICE_ID="${DEVICE_ID:-PC-NODE-01}"
LAT="${LAT:-29.3919}"
LNG="${LNG:-79.4542}"

# ── Python environment & dependencies ───────────────────────────────────────────
echo ""
echo "[1/3] Setting up Python environment & installing dependencies..."

if [ ! -f "venv/bin/activate" ] || [ ! -d "venv/lib/python3.13" ]; then
    echo "      Creating virtual environment (Python 3.13)..."
    rm -rf venv
    python3 -m venv venv
fi
source venv/bin/activate
VENV_PYTHON="$(which python3)"

"$VENV_PYTHON" -m pip install --quiet --upgrade pip setuptools wheel
"$VENV_PYTHON" -m pip install --quiet -r requirements.txt

echo "      ✓ Dependencies ready"

# ── Start recorder ─────────────────────────────────────────────────────────────
echo ""
echo "[2/3] Starting PC audio recorder..."
echo "      Server URL    : $SERVER_URL"
echo "      Device ID     : $DEVICE_ID"
echo "      Location      : $LAT, $LNG"

cd edge
"$VENV_PYTHON" pc_recorder.py \
    --server-url "$SERVER_URL" \
    --device-id "$DEVICE_ID" \
    --lat "$LAT" \
    --lng "$LNG"

echo ""
echo "Recorder stopped."
