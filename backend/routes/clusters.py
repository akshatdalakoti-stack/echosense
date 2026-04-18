from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import yaml

from ..database import get_db
from ..models import Detection

router = APIRouter()


class ClusterConfig(BaseModel):
    id: str
    name: str
    gateway_id: str
    location: dict
    lora_config: dict
    nodes: Optional[List[str]] = None


class ClusterStats(BaseModel):
    cluster_id: str
    gateway_id: str
    total_detections: int
    unique_nodes: int
    avg_confidence: float
    top_species: List[dict]


@router.get("/api/clusters")
def get_clusters():
    """Get cluster configuration from YAML"""
    try:
        with open("edge/clusters.yaml", 'r') as f:
            config = yaml.safe_load(f)
        return {"clusters": config.get("clusters", [])}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Cluster configuration not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading config: {e}")


@router.get("/api/clusters/{cluster_id}")
def get_cluster(cluster_id: str):
    """Get specific cluster configuration"""
    try:
        with open("edge/clusters.yaml", 'r') as f:
            config = yaml.safe_load(f)
        
        clusters = config.get("clusters", [])
        cluster = next((c for c in clusters if c['id'] == cluster_id), None)
        
        if not cluster:
            raise HTTPException(status_code=404, detail=f"Cluster {cluster_id} not found")
        
        return cluster
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Cluster configuration not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading config: {e}")


@router.get("/api/clusters/{cluster_id}/stats")
def get_cluster_stats(cluster_id: str, db: Session = Depends(get_db)):
    """Get statistics for a specific cluster"""
    # Get detections for this cluster
    detections = db.query(Detection).filter(Detection.cluster_id == cluster_id).all()
    
    if not detections:
        return {
            "cluster_id": cluster_id,
            "total_detections": 0,
            "unique_nodes": 0,
            "avg_confidence": 0.0,
            "top_species": []
        }
    
    # Calculate stats
    unique_nodes = len(set(d.device_id for d in detections))
    avg_confidence = sum(d.confidence for d in detections) / len(detections)
    
    # Top species
    species_count = {}
    for d in detections:
        species_count[d.species] = species_count.get(d.species, 0) + 1
    
    top_species = sorted(
        [{"species": k, "count": v} for k, v in species_count.items()],
        key=lambda x: x["count"],
        reverse=True
    )[:5]
    
    return {
        "cluster_id": cluster_id,
        "gateway_id": detections[0].gateway_id if detections else None,
        "total_detections": len(detections),
        "unique_nodes": unique_nodes,
        "avg_confidence": round(avg_confidence, 4),
        "top_species": top_species
    }
