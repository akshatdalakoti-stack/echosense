from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Dict, List
from datetime import datetime, timedelta

from ..database import get_db
from ..models import Detection

router = APIRouter()


@router.get("/api/metrics/overview")
def get_metrics_overview(db: Session = Depends(get_db)):
    """Get overall system metrics"""
    total_detections = db.query(Detection).count()
    
    # Detections in last hour
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    recent_detections = db.query(Detection).filter(Detection.timestamp >= one_hour_ago).count()
    
    # Unique clusters
    clusters = db.query(Detection.cluster_id).distinct().all()
    cluster_count = len(clusters)
    
    # Unique gateways
    gateways = db.query(Detection.gateway_id).distinct().all()
    gateway_count = len(gateways)
    
    # Unique nodes
    nodes = db.query(Detection.device_id).distinct().all()
    node_count = len(nodes)
    
    # Average confidence
    avg_confidence = db.query(Detection.confidence).all()
    if avg_confidence:
        avg_conf = sum(c[0] for c in avg_confidence) / len(avg_confidence)
    else:
        avg_conf = 0.0
    
    return {
        "total_detections": total_detections,
        "recent_detections_1h": recent_detections,
        "unique_clusters": cluster_count,
        "unique_gateways": gateway_count,
        "unique_nodes": node_count,
        "average_confidence": round(avg_conf, 4),
    }


@router.get("/api/metrics/cluster/{cluster_id}")
def get_cluster_metrics(cluster_id: str, db: Session = Depends(get_db)):
    """Get metrics for a specific cluster"""
    detections = db.query(Detection).filter(Detection.cluster_id == cluster_id).all()
    
    if not detections:
        return {
            "cluster_id": cluster_id,
            "total_detections": 0,
            "unique_nodes": 0,
            "average_confidence": 0.0,
            "detections_per_hour": 0.0,
        }
    
    # Basic stats
    total = len(detections)
    unique_nodes = len(set(d.device_id for d in detections))
    avg_confidence = sum(d.confidence for d in detections) / total
    
    # Detections per hour (last 24 hours)
    one_day_ago = datetime.utcnow() - timedelta(days=1)
    recent = db.query(Detection).filter(
        Detection.cluster_id == cluster_id,
        Detection.timestamp >= one_day_ago
    ).count()
    detections_per_hour = recent / 24.0
    
    return {
        "cluster_id": cluster_id,
        "gateway_id": detections[0].gateway_id,
        "total_detections": total,
        "unique_nodes": unique_nodes,
        "average_confidence": round(avg_confidence, 4),
        "detections_per_hour": round(detections_per_hour, 2),
    }


@router.get("/api/metrics/gateway/{gateway_id}")
def get_gateway_metrics(gateway_id: str, db: Session = Depends(get_db)):
    """Get metrics for a specific gateway"""
    detections = db.query(Detection).filter(Detection.gateway_id == gateway_id).all()
    
    if not detections:
        return {
            "gateway_id": gateway_id,
            "total_detections": 0,
            "unique_nodes": 0,
            "average_confidence": 0.0,
            "buffer_size": 0,
        }
    
    # Basic stats
    total = len(detections)
    unique_nodes = len(set(d.device_id for d in detections))
    avg_confidence = sum(d.confidence for d in detections) / total
    cluster_id = detections[0].cluster_id
    
    # Simulated buffer size (would come from gateway in real system)
    buffer_size = 0  # Placeholder
    
    return {
        "gateway_id": gateway_id,
        "cluster_id": cluster_id,
        "total_detections": total,
        "unique_nodes": unique_nodes,
        "average_confidence": round(avg_confidence, 4),
        "buffer_size": buffer_size,
    }


@router.get("/api/metrics/latency")
def get_latency_metrics(db: Session = Depends(get_db)):
    """Get latency metrics (node -> gateway -> server)"""
    # In real system, would track timestamps at each hop
    # For now, return simulated metrics
    
    return {
        "avg_node_gateway_latency_ms": 1500,  # Simulated LoRa latency
        "avg_gateway_server_latency_ms": 2000,  # Simulated LoRa latency
        "avg_end_to_end_latency_ms": 3500,
        "note": "Simulated LoRa latency (1.5-3s per hop)",
    }


@router.get("/api/metrics/packet_loss")
def get_packet_loss_metrics(db: Session = Depends(get_db)):
    """Get packet loss metrics per cluster"""
    # In real system, would track packets sent vs received
    # For now, return simulated metrics based on LoRa config
    
    return {
        "NKT": {"packet_loss_percent": 5.0, "bandwidth_bps": 50},
        "RNK": {"packet_loss_percent": 6.0, "bandwidth_bps": 75},
        "ALM": {"packet_loss_percent": 4.0, "bandwidth_bps": 60},
        "note": "Simulated packet loss based on cluster LoRa configuration",
    }
