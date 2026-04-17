"""
backend/routes/transmission.py - Unified transmission endpoint
=============================================================
Accepts detections via HTTP, MQTT, and CoAP.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import logging

from ..database import get_db, Detection

logger = logging.getLogger(__name__)

router = APIRouter()


class DetectionCreate(BaseModel):
    device_id: str
    species: str
    confidence: float
    timestamp: Optional[datetime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    battery_pct: Optional[int] = None
    temp_c: Optional[int] = None


@router.post("/api/transmit")
def receive_detection(payload: DetectionCreate, db: Session = Depends(get_db)):
    """
    Unified endpoint to receive detections from any transmission protocol.
    Can be called via HTTP, MQTT (via subscriber), or CoAP.
    """
    try:
        # Set timestamp if not provided
        if payload.timestamp is None:
            payload.timestamp = datetime.now(timezone.utc)

        # Check for duplicates
        existing = db.query(Detection).filter(
            Detection.device_id == payload.device_id,
            Detection.timestamp == payload.timestamp,
            Detection.species == payload.species
        ).first()
        
        if existing:
            logger.info(f"Duplicate detection ignored: {payload.device_id}, {payload.timestamp}, {payload.species}")
            return {"status": "duplicate", "message": "Detection already exists"}

        # Create new detection
        detection = Detection(
            device_id=payload.device_id,
            species=payload.species,
            confidence=payload.confidence,
            timestamp=payload.timestamp,
            latitude=payload.latitude,
            longitude=payload.longitude,
            battery_pct=payload.battery_pct,
            temp_c=payload.temp_c
        )
        
        db.add(detection)
        db.commit()
        db.refresh(detection)
        
        logger.info(f"Detection received via transmission endpoint: {payload.device_id}, {payload.species}")
        return {"status": "success", "id": detection.id}
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing detection: {e}")
        raise HTTPException(status_code=500, detail=str(e))
