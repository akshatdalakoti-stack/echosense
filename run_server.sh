#!/bin/bash
# =============================================================================
#  EchoSense — Server Mode (Laptop 2)
#  Runs FastAPI backend server with dashboard for receiving audio and inference
#  =============================================================================

set -euo pipefail
trap "kill 0" EXIT

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

echo "==========================================="
echo "🦉  EchoSense — Server Mode"
echo "==========================================="

# ── Python environment & dependencies ───────────────────────────────────────────
echo ""
echo "[1/2] Setting up Python environment & installing dependencies..."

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

# ── Reset database (optional) ───────────────────────────────────────────────────
if [ "${RESET_DB:-0}" = "1" ]; then
    echo ""
    echo "[2/2] Resetting database..."
    rm -f data/echosense.db
    mkdir -p data
    echo "      ✓ Fresh database ready"
fi

# ── Start backend server ─────────────────────────────────────────────────────────
echo ""
echo "[2/2] Starting FastAPI backend server..."
"$VENV_PYTHON" -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
