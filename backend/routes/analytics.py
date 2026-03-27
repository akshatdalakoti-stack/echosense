from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import Optional, List
import math

from ..database import get_db, Detection

router = APIRouter()


# ── Pydantic Schemas ────────────────────────────────────────────

class ActivityCurveOut(BaseModel):
    species: Optional[str]
    hours: List[int]          # 0–23
    mean_detections: List[float]
    peak_hour: int


class TopSpecies(BaseModel):
    species: str
    count: int


class DiversityOut(BaseModel):
    species_richness: int
    shannon_index: float
    top_species: List[TopSpecies]


# ── Routes ──────────────────────────────────────────────────────

@router.get("/api/analytics/activity-curve", response_model=ActivityCurveOut)
def activity_curve(
    species: Optional[str] = Query(None),
    device_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Group detections by hour of day (0–23).
    Returns mean detections per hour and peak hour.
    """
    query = db.query(Detection)

    if species:
        query = query.filter(Detection.species == species)
    if device_id:
        query = query.filter(Detection.device_id == device_id)

    detections = query.all()

    # Count detections per hour
    hour_counts = [0] * 24
    for det in detections:
        hour_counts[det.timestamp.hour] += 1

    # Find number of unique days to compute mean
    unique_days = len(set(det.timestamp.date() for det in detections)) or 1
    mean_detections = [round(c / unique_days, 2) for c in hour_counts]

    peak_hour = mean_detections.index(max(mean_detections)) if detections else 0

    return ActivityCurveOut(
        species=species,
        hours=list(range(24)),
        mean_detections=mean_detections,
        peak_hour=peak_hour,
    )


@router.get("/api/analytics/diversity", response_model=DiversityOut)
def diversity(
    device_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Compute biodiversity metrics over last 30 days.
    - species_richness: number of unique species
    - shannon_index: Shannon diversity index
    - top_species: top 5 species by detection count
    """
    cutoff = datetime.utcnow() - timedelta(days=30)

    query = db.query(Detection).filter(Detection.timestamp >= cutoff)
    if device_id:
        query = query.filter(Detection.device_id == device_id)

    detections = query.all()

    # Count per species
    species_counts: dict[str, int] = {}
    for det in detections:
        species_counts[det.species] = species_counts.get(det.species, 0) + 1

    species_richness = len(species_counts)
    total = sum(species_counts.values()) or 1

    # Shannon index: H = -Σ (pi * ln(pi))
    shannon_index = 0.0
    for count in species_counts.values():
        p = count / total
        if p > 0:
            shannon_index -= p * math.log(p)
    shannon_index = round(shannon_index, 4)

    # Top 5 species
    sorted_species = sorted(species_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    top_species = [TopSpecies(species=s, count=c) for s, c in sorted_species]

    return DiversityOut(
        species_richness=species_richness,
        shannon_index=shannon_index,
        top_species=top_species,
    )
