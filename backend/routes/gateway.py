from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional

from ..database import get_db, Detection

router = APIRouter()


class GatewayDetectionCreate(BaseModel):
    device_id: str
    species: str
    confidence: float
    timestamp: datetime
    latitude: float
    longitude: float
    battery_pct: int
    temp_c: int
    gateway_id: str
    cluster_id: str
    gateway_timestamp: Optional[str] = None
    reprocessed: Optional[bool] = False

    @field_validator("confidence")
    @classmethod
    def confidence_must_be_valid(cls, v):
        if v < 0.3:
            raise ValueError("confidence must be >= 0.3")
        return v


class GatewayDetectionOut(BaseModel):
    id: int
    device_id: str
    species: str
    confidence: float
    timestamp: datetime
    latitude: float
    longitude: float
    battery_pct: int
    temp_c: int
    gateway_id: str
    cluster_id: str

    class Config:
        from_attributes = True


@router.post("/api/gateway/detections", response_model=list[GatewayDetectionOut])
def create_gateway_detections(detections: list[GatewayDetectionCreate], db: Session = Depends(get_db)):
    """
    Accept detections from gateways only.
    - Validates gateway_id is present (rejects direct node data)
    - Stores cluster_id for geographic tracking
    - Tracks gateway_timestamp for latency analysis
    """
    # Validate all detections have gateway_id
    for det in detections:
        if not det.gateway_id:
            raise HTTPException(status_code=400, detail="gateway_id is required (direct node data rejected)")
        if not det.cluster_id:
            raise HTTPException(status_code=400, detail="cluster_id is required")

    created = []
    for det in detections:
        db_detection = Detection(
            device_id=det.device_id,
            species=det.species,
            confidence=det.confidence,
            timestamp=det.timestamp,
            latitude=det.latitude,
            longitude=det.longitude,
            battery_pct=det.battery_pct,
            temp_c=det.temp_c,
            gateway_id=det.gateway_id,
            cluster_id=det.cluster_id,
        )
        db.add(db_detection)
        db.commit()
        db.refresh(db_detection)
        created.append(db_detection)

    return created


@router.get("/api/gateway/stats")
def get_gateway_stats(gateway_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Get statistics for gateways"""
    query = db.query(Detection)
    
    if gateway_id:
        query = query.filter(Detection.gateway_id == gateway_id)
    
    detections = query.all()
    
    stats = {
        "total_detections": len(detections),
        "unique_gateways": len(set(d.gateway_id for d in detections if d.gateway_id)),
        "unique_clusters": len(set(d.cluster_id for d in detections if d.cluster_id)),
    }
    
    if gateway_id:
        gateway_detections = [d for d in detections if d.gateway_id == gateway_id]
        stats["gateway_detections"] = len(gateway_detections)
        if gateway_detections:
            cluster_id = gateway_detections[0].cluster_id
            stats["cluster_id"] = cluster_id
    
    return stats
