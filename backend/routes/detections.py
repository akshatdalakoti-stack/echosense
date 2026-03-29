from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, validator
from datetime import datetime
from typing import Optional, List

from ..database import get_db, Detection, Device
from ..logic.binary_parser import parse_binary_payload

router = APIRouter()


# ── Pydantic Schemas ────────────────────────────────────────────

class DetectionCreate(BaseModel):
    device_id: str
    species: str
    confidence: float
    timestamp: datetime
    latitude: float
    longitude: float
    battery_pct: int
    temp_c: int

    @validator("confidence")
    def confidence_must_be_valid(cls, v):
        if v < 0.3:
            raise ValueError("confidence must be >= 0.3")
        return v


class DetectionOut(BaseModel):
    id: int
    device_id: str
    species: str
    confidence: float
    timestamp: datetime
    latitude: float
    longitude: float
    battery_pct: int
    temp_c: int

    class Config:
        from_attributes = True


class SpeciesCount(BaseModel):
    species: str
    count: int


# ── Routes ──────────────────────────────────────────────────────

@router.post("/api/detections", response_model=List[DetectionOut])
def create_detections(detections: List[DetectionCreate], db: Session = Depends(get_db)):
    """
    Accept a JSON list of detection objects.
    - Validates confidence >= 0.3 (handled by Pydantic)
    - Checks for duplicate (device_id + timestamp + species) before inserting
    """
    created = []
    for det in detections:
        # Check for duplicate
        existing = db.query(Detection).filter(
            Detection.device_id == det.device_id,
            Detection.timestamp == det.timestamp,
            Detection.species == det.species,
        ).first()

        if existing:
            continue  # Skip duplicates silently

        new_detection = Detection(
            device_id=det.device_id,
            species=det.species,
            confidence=det.confidence,
            timestamp=det.timestamp,
            latitude=det.latitude,
            longitude=det.longitude,
            battery_pct=det.battery_pct,
            temp_c=det.temp_c,
        )
        db.add(new_detection)
        created.append(new_detection)

    db.commit()
    for d in created:
        db.refresh(d)

    return created


@router.post("/api/ingest/binary")
async def ingest_binary(request: Request, db: Session = Depends(get_db)):
    """
    Accept a raw 22-byte LoRa-style binary payload.
    - Decodes with logic.binary_parser.parse_binary_payload
    - Checks for duplicate (device_id + timestamp + species)
    - Upserts Device.last_seen so the node stays "online" while transmitting
    """
    body = await request.body()
    try:
        data = parse_binary_payload(body)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # ── Upsert device — create on first contact, heartbeat on every packet ──
    device = db.query(Device).filter(Device.id == data["device_id"]).first()
    if device:
        device.last_seen = datetime.utcnow()
        if data.get("battery_pct") is not None:
            device.battery_pct = data["battery_pct"]
    else:
        # Auto-register with coords embedded in the binary payload
        device = Device(
            id=data["device_id"],
            site_name=data["device_id"],   # dashboard can rename later
            lat=data.get("latitude", 0.0),
            lng=data.get("longitude", 0.0),
            battery_pct=data.get("battery_pct", 100),
            last_seen=datetime.utcnow(),
        )
        db.add(device)
    db.commit()

    # ── Check for duplicate detection ───────────────────────────────────
    existing = db.query(Detection).filter(
        Detection.device_id == data["device_id"],
        Detection.timestamp == data["timestamp"],
        Detection.species == data["species"],
    ).first()

    if existing:
        return {"status": "ok", "message": "duplicate ignored"}

    new_detection = Detection(
        device_id=data["device_id"],
        species=data["species"],
        confidence=data["confidence"],
        timestamp=data["timestamp"],
        latitude=data["latitude"],
        longitude=data["longitude"],
        battery_pct=data["battery_pct"],
        temp_c=data["temp_c"],
    )
    db.add(new_detection)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return {"status": "ok", "message": "duplicate ignored"}

    return {"status": "ok", "message": "ingested"}



@router.get("/api/detections", response_model=List[DetectionOut])
def get_detections(
    device_id: Optional[str] = Query(None),
    species: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=10000),
    db: Session = Depends(get_db),
):
    """
    Query detections with optional filters.
    Returns list ordered by timestamp descending.
    """
    query = db.query(Detection)

    if device_id:
        query = query.filter(Detection.device_id == device_id)
    if species:
        query = query.filter(Detection.species == species)

    return query.order_by(Detection.timestamp.desc()).limit(limit).all()


@router.get("/api/detections/today")
def get_today_detections_count(db: Session = Depends(get_db)):
    """
    Returns the total count of detections for the current day.
    """
    today = datetime.utcnow().date()
    start_of_today = datetime(today.year, today.month, today.day)
    count = db.query(func.count(Detection.id)).filter(Detection.timestamp >= start_of_today).scalar()
    return {"count": count}


@router.get("/api/species", response_model=List[SpeciesCount])
def get_species(db: Session = Depends(get_db)):
    """
    Returns list of distinct species with total detection count.
    """
    results = (
        db.query(Detection.species, func.count(Detection.id).label("count"))
        .group_by(Detection.species)
        .order_by(func.count(Detection.id).desc())
        .all()
    )
    return [SpeciesCount(species=row[0], count=row[1]) for row in results]
