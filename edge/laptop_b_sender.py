"""
edge/laptop_b_sender.py — Laptop B Live Audio Sender
=====================================================
Records 3-second audio clips from the microphone every 20 seconds,
applies a lightweight silence gate (VAD), and POSTs the WAV to
Laptop A's /api/audio/ingest endpoint.

Usage (on Laptop B):
    python laptop_b_sender.py --server-url http://192.168.137.1:8000

All options:
    --server-url     http://<LAPTOP_A_IP>:8000  (default: 192.168.137.1)
    --device-id      Name shown in dashboard    (default: PC-EDGE-01)
    --lat / --lng    GPS coords                 (default: Nainital)
    --cycle          Seconds between clips      (default: 20)
    --duration       Seconds to record          (default: 3)
    --skip-vad       Disable silence gate
    --list-devices   List available audio input devices and exit
"""

from __future__ import annotations

import argparse
import io
import logging
import sys
import time
import wave
from datetime import datetime, timezone

import numpy as np
import requests

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("laptop_b")

# ── Constants ─────────────────────────────────────────────────────────────────

DEFAULT_SERVER   = "http://192.168.137.1:8000"
DEFAULT_DEVICE   = "PC-EDGE-01"
DEFAULT_LAT      = 29.3919    # Nainital
DEFAULT_LNG      = 79.4542
SAMPLE_RATE      = 16000      # Hz  (matches ESP32 / BirdNET requirement)
RECORD_SECONDS   = 3
CYCLE_SECONDS    = 20
VAD_RMS_THRESH   = -45.0      # dBFS below which clip is considered silence
REQUEST_TIMEOUT  = 30         # seconds

# ── Audio helpers ─────────────────────────────────────────────────────────────

def _check_sounddevice():
    try:
        import sounddevice as sd
        return sd
    except ImportError:
        log.error("sounddevice not installed. Run:  pip install sounddevice")
        sys.exit(1)


def list_devices():
    sd = _check_sounddevice()
    print("\nAvailable audio input devices:")
    print("-" * 50)
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            print(f"  [{i:2d}] {dev['name']}  ({dev['max_input_channels']} ch, {int(dev['default_samplerate'])} Hz)")
    print()


def record_clip(duration: float, sample_rate: int, device=None) -> np.ndarray:
    """Record mono audio; returns float32 array in [-1, 1]."""
    sd = _check_sounddevice()
    audio = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        device=device,
    )
    sd.wait()
    return audio.squeeze()


def rms_db(audio: np.ndarray) -> float:
    rms = np.sqrt(np.mean(audio ** 2) + 1e-12)
    return 20.0 * np.log10(rms)


def passes_vad(audio: np.ndarray, threshold_db: float = VAD_RMS_THRESH) -> bool:
    db = rms_db(audio)
    log.debug("VAD RMS: %.1f dBFS (threshold %.1f)", db, threshold_db)
    return db >= threshold_db


def to_wav_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
    """Convert float32 numpy array → WAV bytes (16-bit PCM mono)."""
    pcm = (audio * 32767).clip(-32768, 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    buf.seek(0)
    return buf.read()


# ── Send to Laptop A ──────────────────────────────────────────────────────────

def send_clip(
    wav_bytes: bytes,
    server_url: str,
    device_id: str,
    lat: float,
    lng: float,
    battery_pct: int = 100,
    temp_c: int = 25,
    confidence_threshold: float = 0.3,
) -> dict | None:
    """POST WAV to /api/audio/ingest; returns JSON response or None on failure."""
    url = server_url.rstrip("/") + "/api/audio/ingest"
    ts  = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    files = {"file": (f"{device_id}_{ts}.wav", wav_bytes, "audio/wav")}
    data  = {
        "device_id":            device_id,
        "latitude":             lat,
        "longitude":            lng,
        "battery_pct":          battery_pct,
        "temp_c":               temp_c,
        "confidence_threshold": confidence_threshold,
    }
    try:
        resp = requests.post(url, files=files, data=data, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        log.error("✗ Cannot reach %s — is the server running?", url)
    except requests.exceptions.Timeout:
        log.error("✗ Request timed out after %ds", REQUEST_TIMEOUT)
    except requests.exceptions.HTTPError as e:
        log.error("✗ HTTP %s — %s", e.response.status_code, e.response.text[:200])
    except Exception as e:
        log.error("✗ Unexpected error: %s", e)
    return None


# ── Main loop ─────────────────────────────────────────────────────────────────

def run(args: argparse.Namespace) -> None:
    log.info("=" * 60)
    log.info("EchoSense Laptop B — Live Audio Sender")
    log.info("  Server URL  : %s", args.server_url)
    log.info("  Device ID   : %s", args.device_id)
    log.info("  Location    : %.4f, %.4f", args.lat, args.lng)
    log.info("  Cycle       : %ds record + %ds wait",
             args.duration, args.cycle - args.duration)
    log.info("  VAD gate    : %s", "disabled" if args.skip_vad else f"{VAD_RMS_THRESH} dBFS")
    log.info("=" * 60)
    log.info("Press Ctrl+C to stop.\n")

    cycle = 0
    try:
        while True:
            cycle += 1
            t0 = time.monotonic()
            log.info("── Cycle %d  [%s] ──────────────────────",
                     cycle, datetime.now().strftime("%H:%M:%S"))

            # 1. Record
            try:
                audio = record_clip(args.duration, SAMPLE_RATE, device=args.input_device)
            except Exception as exc:
                log.error("Recording failed (%s), skipping cycle.", exc)
                time.sleep(args.cycle)
                continue

            # 2. VAD
            if not args.skip_vad:
                if not passes_vad(audio):
                    log.info("  VAD: silence — skipping upload.")
                    elapsed = time.monotonic() - t0
                    time.sleep(max(0.0, args.cycle - elapsed))
                    continue
                log.info("  VAD: audio detected ✓")

            # 3. Convert to WAV
            wav_bytes = to_wav_bytes(audio, SAMPLE_RATE)
            log.info("  WAV: %d bytes (%.1f s @ %d Hz)",
                     len(wav_bytes), args.duration, SAMPLE_RATE)

            # 4. Send
            result = send_clip(
                wav_bytes,
                server_url=args.server_url,
                device_id=args.device_id,
                lat=args.lat,
                lng=args.lng,
                confidence_threshold=args.confidence,
            )

            if result:
                n = result.get("count", 0)
                dets = result.get("detections", [])
                if n > 0:
                    log.info("  ✓ Sent — %d detection(s):", n)
                    for d in dets:
                        log.info("      • %s  (conf=%.2f)",
                                 d.get("common_name") or d.get("species"), d.get("confidence"))
                else:
                    log.info("  ✓ Sent — no birds detected.")
            else:
                log.warning("  ✗ Send failed (will retry next cycle).")

            # 5. Wait until next cycle
            elapsed = time.monotonic() - t0
            wait = max(0.0, args.cycle - elapsed)
            log.info("  Cycle done in %.1fs — waiting %.1fs…\n", elapsed, wait)
            time.sleep(wait)

    except KeyboardInterrupt:
        log.info("\nStopped by user.")


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="EchoSense Laptop B — records audio and sends to Laptop A",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--server-url",    default=DEFAULT_SERVER,
                   help="Laptop A server (http://192.168.137.1:8000)")
    p.add_argument("--device-id",     default=DEFAULT_DEVICE,
                   help="Node name shown in dashboard")
    p.add_argument("--lat",           type=float, default=DEFAULT_LAT)
    p.add_argument("--lng",           type=float, default=DEFAULT_LNG)
    p.add_argument("--cycle",         type=int,   default=CYCLE_SECONDS,
                   help="Seconds between clip uploads")
    p.add_argument("--duration",      type=int,   default=RECORD_SECONDS,
                   help="Seconds to record per clip")
    p.add_argument("--confidence",    type=float, default=0.3,
                   help="BirdNET confidence threshold")
    p.add_argument("--skip-vad",      action="store_true",
                   help="Disable silence gate (send all clips)")
    p.add_argument("--input-device",  type=int,   default=None,
                   help="Sounddevice input device index (see --list-devices)")
    p.add_argument("--list-devices",  action="store_true",
                   help="List available audio input devices and exit")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.list_devices:
        list_devices()
        sys.exit(0)
    run(args)
