"""
backend/routes/audio_ingest.py — Live Audio Ingest Endpoint
============================================================
Receives raw 3-second WAV clips from Laptop B (or any edge node),
runs BirdNET server-side, and persists detections to the database.

POST /api/audio/ingest
  Form fields:
    file        : WAV audio clip (multipart)
    device_id   : str   (e.g. "PC-EDGE-01")
    latitude    : float
    longitude   : float
    battery_pct : int   (optional, default 100)
    temp_c      : int   (optional, default 25)

Returns:
    {"status": "ok", "detections": [...], "count": N}
"""

from __future__ import annotations

import io
import logging
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db, Detection, Device

logger = logging.getLogger(__name__)

router = APIRouter()

# ── Optional heavy imports ────────────────────────────────────────────────────

try:
    from birdnetlib import Recording
    from birdnetlib.analyzer import Analyzer
    _BIRDNET_AVAILABLE = True
    _analyzer = None  # lazy-load once

    def _get_analyzer() -> Analyzer:
        global _analyzer
        if _analyzer is None:
            logger.info("Loading BirdNET analyzer (first call)…")
            _analyzer = Analyzer()
            logger.info("BirdNET analyzer ready.")
        return _analyzer

except ImportError:
    _BIRDNET_AVAILABLE = False
    logger.warning("birdnetlib not installed — /api/audio/ingest will return empty detections.")

    def _get_analyzer():
        return None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _run_birdnet(wav_bytes: bytes, min_conf: float = 0.0) -> list[dict]:
    """Run BirdNET on raw WAV bytes; returns list of detection dicts."""
    if not _BIRDNET_AVAILABLE:
        return []

    # Write to a temp file (birdnetlib needs a file path)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_bytes)
        tmp_path = tmp.name

    try:
        analyzer = _get_analyzer()
        recording = Recording(analyzer, tmp_path, min_conf=min_conf)
        recording.analyze()
        results = []
        for det in (recording.detections or []):
            results.append({
                "species":     det.get("scientific_name", det.get("species", "Unknown")),
                "common_name": det.get("common_name", "Unknown"),
                "confidence":  float(det.get("confidence", 0.0)),
                "start_time":  float(det.get("start_time", 0.0)),
                "end_time":    float(det.get("end_time", 3.0)),
            })
        return results
    except Exception as exc:
        logger.error("BirdNET analysis failed: %s", exc)
        return []
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def _ensure_device(db: Session, device_id: str, lat: float, lng: float,
                   battery_pct: int) -> Device:
    """Auto-register device on first contact; heartbeat on every call."""
    device = db.query(Device).filter(Device.id == device_id).first()
    if device is None:
        device = Device(
            id=device_id,
            site_name=device_id,
            lat=lat,
            lng=lng,
            battery_pct=battery_pct,
            last_seen=datetime.now(timezone.utc),
        )
        db.add(device)
        logger.info("Auto-registered new device: %s @ %.4f, %.4f", device_id, lat, lng)
    else:
        device.last_seen = datetime.now(timezone.utc)
        device.battery_pct = battery_pct
    db.commit()
    return device


# ── Route ─────────────────────────────────────────────────────────────────────

@router.post("/api/audio/ingest")
async def audio_ingest(
    file: UploadFile,
    device_id: str = Form(default="PC-EDGE-01"),
    latitude: float = Form(default=29.3919),
    longitude: float = Form(default=79.4542),
    battery_pct: int = Form(default=100),
    temp_c: int = Form(default=25),
    confidence_threshold: float = Form(default=0.3),
    db: Session = Depends(get_db),
):
    """
    Receive a 3-second WAV clip, run BirdNET, persist detections.
    Called by Laptop B every ~20 seconds.
    """
    # Validate file type
    fname = file.filename or ""
    if not (fname.lower().endswith(".wav") or file.content_type in ("audio/wav", "audio/wave", "audio/x-wav")):
        raise HTTPException(status_code=400, detail="Only WAV audio files are accepted.")

    wav_bytes = await file.read()
    if len(wav_bytes) < 44:  # WAV header minimum
        raise HTTPException(status_code=400, detail="WAV file is too small or empty.")

    timestamp = datetime.now(timezone.utc)
    logger.info("[INGEST] %s from device=%s lat=%.4f lng=%.4f size=%d bytes",
                fname, device_id, latitude, longitude, len(wav_bytes))

    # ── Optionally save clip to disk ───────────────────────────────────────
    clips_dir = Path("data") / "clips" / device_id
    try:
        clips_dir.mkdir(parents=True, exist_ok=True)
        clip_name = timestamp.strftime("%Y%m%d_%H%M%S") + ".wav"
        (clips_dir / clip_name).write_bytes(wav_bytes)
    except Exception as exc:
        logger.warning("Could not save clip to disk: %s", exc)

    # ── Ensure device exists ───────────────────────────────────────────────
    _ensure_device(db, device_id, latitude, longitude, battery_pct)

    # ── Run BirdNET ────────────────────────────────────────────────────────
    raw = _run_birdnet(wav_bytes, min_conf=0.0)
    filtered = [d for d in raw if d["confidence"] >= confidence_threshold]

    logger.info("[INGEST] BirdNET: %d raw, %d above threshold=%.2f",
                len(raw), len(filtered), confidence_threshold)

    # ── Persist detections ─────────────────────────────────────────────────
    saved = []
    for det in filtered:
        # Skip pure unknowns
        if det["species"].lower() in ("unknown", ""):
            continue

        # Dedup check
        exists = db.query(Detection).filter(
            Detection.device_id == device_id,
            Detection.species == det["species"],
            Detection.timestamp == timestamp,
        ).first()
        if exists:
            continue

        new_det = Detection(
            device_id=device_id,
            species=det["species"],
            confidence=det["confidence"],
            timestamp=timestamp,
            latitude=latitude,
            longitude=longitude,
            battery_pct=battery_pct,
            temp_c=temp_c,
        )
        db.add(new_det)
        saved.append({
            "species":     det["species"],
            "common_name": det.get("common_name", ""),
            "confidence":  det["confidence"],
        })

    db.commit()
    logger.info("[INGEST] Saved %d detection(s) to DB.", len(saved))

    return {
        "status":     "ok",
        "device_id":  device_id,
        "timestamp":  timestamp.isoformat(),
        "detections": saved,
        "count":      len(saved),
        "birdnet_available": _BIRDNET_AVAILABLE,
    }
