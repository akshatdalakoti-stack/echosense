#!/bin/bash

# Trap Ctrl+C to kill background processes
trap "kill 0" EXIT

# Resolve the project root (where this script lives)
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

# Activate venv if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

echo "==========================================="
echo "🦉 Starting EchoSense (Live BirdNET Mode)"
echo "==========================================="

echo "[1/2] Starting FastAPI Backend..."
# Run from project root so relative imports (from .database ...) work
uvicorn backend.main:app --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!
sleep 2
# Quick health check
if kill -0 $BACKEND_PID 2>/dev/null; then
    echo "      Backend running on http://127.0.0.1:8000"
else
    echo "      ✗ Backend FAILED to start. Check backend.log:"
    cat backend.log
    exit 1
fi

echo "[2/2] Starting Edge Simulator (Real Audio & BirdNET Analysis)..."
cd edge
mkdir -p recordings
python3 simulator.py --low-bandwidth --watch > edge_app.log 2>&1 &
SIM_PID=$!
echo "      Simulator running. Waiting for .wav files in 'edge/recordings'..."

echo ""
echo "🦉 EchoSense is fully running!"
echo "   Open your browser to: http://127.0.0.1:8000/dashboard/index.html"
echo ""
echo "Drop .wav files into the 'edge/recordings' directory to trigger BirdNET analysis."
echo "Press [CTRL+C] to stop all services."

# Wait indefinitely until interrupted
wait
