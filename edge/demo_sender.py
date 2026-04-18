"""
Demo Sender for Hierarchical Edge Architecture

Sends specific test payloads to clusters for controlled demo scenarios.
"""

import argparse
import json
import logging
import random
import sys
import time
from datetime import datetime, timezone
from typing import Dict, List

import requests
import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("demo_sender")

# Demo species
_DEMO_SPECIES = [
    "Pycnonotus leucogenys",      # Himalayan Bulbul
    "Urocissa erythroryncha",     # Red-billed Blue Magpie
    "Eumyias thalassinus",        # Verditer Flycatcher
    "Turdus boulboul",            # Grey-winged Blackbird
    "Lophura leucomelanos",       # Kalij Pheasant
]


def load_clusters(config_path: str) -> Dict:
    """Load cluster configuration from YAML"""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def generate_detection(node_id: str, cluster_id: str, cluster_config: Dict) -> Dict:
    """Generate a demo detection"""
    gateway_id = cluster_config['gateway_id']
    location = cluster_config.get("location", {})
    
    return {
        "node_id": node_id,
        "cluster_id": cluster_id,
        "gateway_id": gateway_id,
        "species": random.choice(_DEMO_SPECIES),
        "confidence": round(random.uniform(0.6, 0.95), 4),
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "latitude": location.get("lat", 0.0),
        "longitude": location.get("lng", 0.0),
        "battery_pct": random.randint(80, 100),
        "temp_c": random.randint(20, 35),
        "gateway_timestamp": datetime.now(tz=timezone.utc).isoformat(),
    }


def send_to_gateway(detection: Dict, gateway_url: str) -> bool:
    """Send detection to gateway"""
    try:
        response = requests.post(gateway_url, json=detection, timeout=5)
        if response.status_code == 200:
            logger.info(f"Sent to gateway: {detection['node_id']}")
            return True
        else:
            logger.warning(f"Gateway returned {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Send failed: {e}")
        return False


def scenario_normal_load(config: Dict, cluster_id: str, gateway_host: str, gateway_port: int):
    """Normal load scenario - steady stream of detections"""
    logger.info(f"Running normal load scenario for cluster {cluster_id}")
    
    clusters = config.get("clusters", [])
    cluster = next((c for c in clusters if c['id'] == cluster_id), None)
    
    if not cluster:
        logger.error(f"Cluster {cluster_id} not found")
        return
    
    nodes = cluster.get("nodes", [f"{cluster_id}-NODE-{i:03d}" for i in range(1, 6)])
    gateway_url = f"http://{gateway_host}:{gateway_port}/detections"
    
    for i in range(20):
        node_id = random.choice(nodes)
        detection = generate_detection(node_id, cluster_id, cluster)
        send_to_gateway(detection, gateway_url)
        time.sleep(1)


def scenario_high_load(config: Dict, cluster_id: str, gateway_host: str, gateway_port: int):
    """High load scenario - burst of detections"""
    logger.info(f"Running high load scenario for cluster {cluster_id}")
    
    clusters = config.get("clusters", [])
    cluster = next((c for c in clusters if c['id'] == cluster_id), None)
    
    if not cluster:
        logger.error(f"Cluster {cluster_id} not found")
        return
    
    nodes = cluster.get("nodes", [f"{cluster_id}-NODE-{i:03d}" for i in range(1, 6)])
    gateway_url = f"http://{gateway_host}:{gateway_port}/detections"
    
    for i in range(50):
        node_id = random.choice(nodes)
        detection = generate_detection(node_id, cluster_id, cluster)
        send_to_gateway(detection, gateway_url)
        time.sleep(0.1)  # Fast burst


def scenario_gateway_down(config: Dict, cluster_id: str, gateway_host: str, gateway_port: int):
    """Gateway down scenario - simulate unavailability"""
    logger.info(f"Running gateway down scenario for cluster {cluster_id}")
    
    clusters = config.get("clusters", [])
    cluster = next((c for c in clusters if c['id'] == cluster_id), None)
    
    if not cluster:
        logger.error(f"Cluster {cluster_id} not found")
        return
    
    nodes = cluster.get("nodes", [f"{cluster_id}-NODE-{i:03d}" for i in range(1, 6)])
    gateway_url = f"http://{gateway_host}:{gateway_port}/detections"
    
    # Use wrong port to simulate gateway down
    wrong_url = f"http://{gateway_host}:{gateway_port + 999}/detections"
    
    for i in range(10):
        node_id = random.choice(nodes)
        detection = generate_detection(node_id, cluster_id, cluster)
        success = send_to_gateway(detection, wrong_url)
        if not success:
            logger.info(f"Expected failure: gateway down")
        time.sleep(1)


def scenario_cluster_isolation(config: Dict, cluster_id: str, gateway_host: str, gateway_port: int):
    """Cluster isolation scenario - no connectivity"""
    logger.info(f"Running cluster isolation scenario for cluster {cluster_id}")
    
    logger.info("Simulating network isolation - no packets sent")
    logger.info("Nodes buffer locally, retry when connection restored")
    
    # Just log the scenario, don't actually send
    time.sleep(5)


def main():
    parser = argparse.ArgumentParser(description="Demo Sender for Hierarchical Edge Architecture")
    parser.add_argument("--config", required=True, help="Path to clusters.yaml")
    parser.add_argument("--scenario", choices=["normal", "high-load", "gateway-down", "cluster-isolation"],
                        default="normal", help="Demo scenario")
    parser.add_argument("--cluster", required=True, help="Cluster ID to target")
    parser.add_argument("--gateway-host", default="localhost", help="Gateway host")
    parser.add_argument("--gateway-port", type=int, default=9001, help="Gateway port")
    
    args = parser.parse_args()
    
    # Load cluster configuration
    config = load_clusters(args.config)
    
    # Run scenario
    if args.scenario == "normal":
        scenario_normal_load(config, args.cluster, args.gateway_host, args.gateway_port)
    elif args.scenario == "high-load":
        scenario_high_load(config, args.cluster, args.gateway_host, args.gateway_port)
    elif args.scenario == "gateway-down":
        scenario_gateway_down(config, args.cluster, args.gateway_host, args.gateway_port)
    elif args.scenario == "cluster-isolation":
        scenario_cluster_isolation(config, args.cluster, args.gateway_host, args.gateway_port)
    
    logger.info("Demo scenario completed")


if __name__ == "__main__":
    main()
