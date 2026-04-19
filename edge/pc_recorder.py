"""
edge/pc_recorder.py — PC-based audio recorder for ESP32 replacement
==================================================================
Records 3-second audio clips every 20 seconds from built-in microphone,
applies VAD filtration, and sends audio to backend for server-side inference.

Usage:
    python pc_recorder.py --server-url http://192.168.1.100:8000 --device-id PC-NODE-01
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np
import requests
import sounddevice as sd
import scipy.signal

# Allow running from any directory
sys.path.insert(0, str(Path(__file__).parent))
from vad import _rms_db, is_active, filter_audio

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("pc_recorder")

# Constants
SAMPLE_RATE = 16000  # 16 kHz (matching ESP32)
RECORD_SECONDS = 3
CYCLE_SECONDS = 20  # 3s record + 17s wait
VAD_THRESHOLD_DB = -40.0  # RMS threshold for VAD


def record_audio(duration: float, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    """Record audio from default microphone."""
    logger.info(f"Recording {duration} seconds of audio...")
    try:
        # Record at system sample rate, will resample later
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype='float32',
        )
        sd.wait()  # Wait until recording is finished
        logger.info(f"Recorded {len(recording)} samples")
        return recording.squeeze()
    except Exception as e:
        logger.error(f"Recording failed: {e}")
        raise


def convert_to_wav(audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> bytes:
    """Convert numpy audio array to WAV bytes."""
    # Convert to 16-bit PCM
    audio_int16 = (audio * 32767).astype(np.int16)
    
    # Create WAV file in memory
    import io
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_int16.tobytes())
    
    wav_buffer.seek(0)
    return wav_buffer.read()


def apply_vad(audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> bool:
    """Apply VAD to check if audio contains meaningful sound."""
    try:
        # Use the VAD from vad.py
        active = is_active(audio, sample_rate, rms_min=VAD_THRESHOLD_DB)
        logger.info(f"VAD result: {'PASS' if active else 'FAIL (silence)'}")
        return active
    except Exception as e:
        logger.warning(f"VAD failed, assuming pass: {e}")
        return True  # Fail open to avoid losing data


def send_to_backend(
    wav_data: bytes,
    server_url: str,
    device_id: str,
    lat: float,
    lng: float,
) -> bool:
    """Send WAV audio to backend for classification."""
    classify_url = f"{server_url}/api/process/classify"
    
    files = {'file': ('recording.wav', wav_data, 'audio/wav')}
    data = {
        'confidence_threshold': 0.3,
        'multi_label': False,
        'device_id': device_id,
        'latitude': lat,
        'longitude': lng,
    }
    
    try:
        response = requests.post(
            classify_url,
            files=files,
            data=data,
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        logger.info(f"✓ Sent to backend, got {result.get('count', 0)} detections")
        return True
    except requests.RequestException as e:
        logger.error(f"✗ Failed to send to backend: {e}")
        return False


def save_clip_locally(wav_data: bytes, output_dir: Path, device_id: str) -> Optional[Path]:
    """Save audio clip to local directory for debugging."""
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"{device_id}_{timestamp}.wav"
        filepath = output_dir / filename
        
        with open(filepath, 'wb') as f:
            f.write(wav_data)
        
        logger.info(f"Saved clip to {filepath}")
        return filepath
    except Exception as e:
        logger.warning(f"Failed to save clip locally: {e}")
        return None


def cleanup_old_clips(output_dir: Path, keep_count: int = 100):
    """Clean up old clips, keeping only the most recent ones."""
    try:
        if not output_dir.exists():
            return
        
        clips = sorted(output_dir.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
        
        if len(clips) > keep_count:
            for old_clip in clips[keep_count:]:
                old_clip.unlink()
                logger.debug(f"Deleted old clip: {old_clip}")
    except Exception as e:
        logger.warning(f"Failed to cleanup old clips: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="PC audio recorder for ESP32 replacement"
    )
    parser.add_argument(
        "--server-url",
        default=os.environ.get("SERVER_URL", "http://127.0.0.1:8000"),
        help="Backend server URL (default: http://127.0.0.1:8000)"
    )
    parser.add_argument(
        "--device-id",
        default=os.environ.get("DEVICE_ID", "PC-NODE-01"),
        help="Device ID (default: PC-NODE-01)"
    )
    parser.add_argument(
        "--lat",
        type=float,
        default=float(os.environ.get("LAT", "29.3919")),
        help="Latitude (default: 29.3919 - Nainital)"
    )
    parser.add_argument(
        "--lng",
        type=float,
        default=float(os.environ.get("LNG", "79.4542")),
        help="Longitude (default: 79.4542 - Nainital)"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("edge/recordings/pc"),
        help="Directory to store recorded clips"
    )
    parser.add_argument(
        "--keep-clips",
        type=int,
        default=100,
        help="Number of clips to keep locally (default: 100)"
    )
    parser.add_argument(
        "--skip-vad",
        action="store_true",
        help="Skip VAD and send all clips"
    )
    
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("PC Audio Recorder Starting")
    logger.info(f"  Server URL    : {args.server_url}")
    logger.info(f"  Device ID     : {args.device_id}")
    logger.info(f"  Location      : {args.lat}, {args.lng}")
    logger.info(f"  Cycle time    : {CYCLE_SECONDS}s ({RECORD_SECONDS}s record + {CYCLE_SECONDS - RECORD_SECONDS}s wait)")
    logger.info(f"  VAD enabled   : {not args.skip_vad}")
    logger.info("=" * 60)
    
    cycle_count = 0
    
    try:
        while True:
            cycle_start = time.time()
            cycle_count += 1
            logger.info(f"--- Cycle {cycle_count} ---")
            
            # Record audio
            try:
                audio = record_audio(RECORD_SECONDS, SAMPLE_RATE)
            except Exception as e:
                logger.error(f"Recording failed, skipping this cycle: {e}")
                time.sleep(CYCLE_SECONDS)
                continue
            
            # Apply VAD
            vad_passed = args.skip_vad or apply_vad(audio, SAMPLE_RATE)
            
            if vad_passed:
                # Convert to WAV
                wav_data = convert_to_wav(audio, SAMPLE_RATE)
                
                # Send to backend
                success = send_to_backend(
                    wav_data,
                    args.server_url,
                    args.device_id,
                    args.lat,
                    args.lng
                )
                
                # Save locally for debugging (if failed or periodically)
                if not success or cycle_count % 10 == 0:
                    save_clip_locally(wav_data, args.output_dir, args.device_id)
                
                # Cleanup old clips
                cleanup_old_clips(args.output_dir, args.keep_clips)
            else:
                logger.info("VAD rejected clip (silence)")
            
            # Calculate remaining wait time
            elapsed = time.time() - cycle_start
            wait_time = max(0, CYCLE_SECONDS - elapsed)
            
            logger.info(f"Cycle complete in {elapsed:.1f}s, waiting {wait_time:.1f}s...")
            time.sleep(wait_time)
            
    except KeyboardInterrupt:
        logger.info("Shutting down gracefully...")


if __name__ == "__main__":
    main()
