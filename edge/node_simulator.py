"""
Node Simulator for Hierarchical Edge Architecture

Simulates multiple edge nodes across clusters, each sending metadata to their assigned gateway.
"""

import argparse
import json
import logging
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import requests
import yaml

from lora_simulator import LoRaSimulator, load_lora_config

# Allow running from any directory
sys.path.insert(0, str(Path(__file__).parent))
from buffer import LocalBuffer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("node_simulator")

# Demo species pool
_DEMO_SPECIES = [
    "Pycnonotus leucogenys",      # Himalayan Bulbul
    "Urocissa erythroryncha",     # Red-billed Blue Magpie
    "Eumyias thalassinus",        # Verditer Flycatcher
    "Turdus boulboul",            # Grey-winged Blackbird
    "Lophura leucomelanos",       # Kalij Pheasant
    "Phoenicurus leucocephalus",  # White-capped Water Redstart
    "Phoenicurus fuliginosus",    # Plumbeous Water Redstart
    "Garrulax albogularis",       # White-throated Laughingthrush
    "Heterophasia capistrata",    # Rufous Sibia
    "Myophonus caeruleus",        # Blue Whistling Thrush
]

_DEMO_SPECIES_WEIGHTS = {
    "Pycnonotus leucogenys": 100,      # Common
    "Urocissa erythroryncha": 80,      # Common
    "Eumyias thalassinus": 60,         # Uncommon
    "Turdus boulboul": 50,             # Uncommon
    "Lophura leucomelanos": 30,        # Rare
    "Phoenicurus leucocephalus": 40,   # Uncommon
    "Phoenicurus fuliginosus": 35,     # Uncommon
    "Garrulax albogularis": 25,        # Rare
    "Heterophasia capistrata": 20,     # Rare
    "Myophonus caeruleus": 15,         # Very rare
}


class Node:
    """Simulates a single edge node"""
    
    def __init__(self, node_id: str, cluster_id: str, cluster_config: Dict, gateway_url: str):
        self.node_id = node_id
        self.cluster_id = cluster_id
        self.gateway_url = gateway_url
        self.location = cluster_config.get("location", {})
        self.lora_config = load_lora_config(cluster_config)
        self.lora_sim = LoRaSimulator(self.lora_config)
        self.buffer = LocalBuffer(f"buffer_{node_id}.csv")
        self.detection_count = 0
        
    def generate_detection(self) -> Dict:
        """Generate a fake detection for demo"""
        species = random.choices(
            _DEMO_SPECIES,
            weights=[_DEMO_SPECIES_WEIGHTS[s] for s in _DEMO_SPECIES]
        )[0]
        
        weight = _DEMO_SPECIES_WEIGHTS[species]
        max_weight = max(_DEMO_SPECIES_WEIGHTS.values())
        min_weight = min(_DEMO_SPECIES_WEIGHTS.values())
        normalized_weight = (weight - min_weight) / (max_weight - min_weight)
        
        if normalized_weight > 0.7:
            conf_min, conf_max = 0.75, 1.0
        elif normalized_weight > 0.3:
            conf_min, conf_max = 0.65, 0.90
        else:
            conf_min, conf_max = 0.55, 0.80
        
        confidence = round(random.uniform(conf_min, conf_max), 4)
        
        return {
            "node_id": self.node_id,
            "cluster_id": self.cluster_id,
            "species": species,
            "confidence": confidence,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "latitude": self.location.get("lat", 0.0),
            "longitude": self.location.get("lng", 0.0),
            "battery_pct": random.randint(80, 100),
            "temp_c": random.randint(20, 35),
        }
    
    def send_detection(self, detection: Dict) -> bool:
        """Send detection to gateway via LoRa simulation"""
        payload = json.dumps(detection).encode('utf-8')
        
        def callback(data):
            try:
                response = requests.post(
                    self.gateway_url,
                    json=json.loads(data.decode('utf-8')),
                    timeout=10
                )
                if response.status_code == 200:
                    logger.info(f"{self.node_id}: Detection sent successfully")
                    return True
                else:
                    logger.warning(f"{self.node_id}: Gateway returned {response.status_code}")
                    return False
            except Exception as e:
                logger.error(f"{self.node_id}: Send failed: {e}")
                return False
        
        success = self.lora_sim.send(payload, callback)
        if not success:
            logger.warning(f"{self.node_id}: Packet lost (LoRa simulation)")
            # Buffer locally
            self.buffer.add(detection)
        
        return success
    
    def run(self, interval: float = 5.0):
        """Run node simulation loop"""
        logger.info(f"{self.node_id}: Starting node in cluster {self.cluster_id}")
        logger.info(f"{self.node_id}: Gateway URL: {self.gateway_url}")
        logger.info(f"{self.node_id}: LoRa config: {self.lora_config.frequency}MHz, {self.lora_config.bandwidth}bps")
        
        while True:
            detection = self.generate_detection()
            self.send_detection(detection)
            self.detection_count += 1
            time.sleep(interval)


def load_clusters(config_path: str) -> Dict:
    """Load cluster configuration from YAML"""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def main():
    parser = argparse.ArgumentParser(description="Node Simulator for Hierarchical Edge Architecture")
    parser.add_argument("--config", required=True, help="Path to clusters.yaml")
    parser.add_argument("--clusters", help="Comma-separated cluster IDs to simulate (default: all)")
    parser.add_argument("--gateway-host", default="localhost", help="Gateway host")
    parser.add_argument("--gateway-port", type=int, default=9001, help="Gateway port")
    parser.add_argument("--interval", type=float, default=5.0, help="Detection interval in seconds")
    parser.add_argument("--nodes-per-cluster", type=int, default=5, help="Nodes per cluster")
    
    args = parser.parse_args()
    
    # Load cluster configuration
    config = load_clusters(args.config)
    clusters = config.get("clusters", [])
    
    # Filter clusters if specified
    if args.clusters:
        cluster_ids = args.clusters.split(',')
        clusters = [c for c in clusters if c['id'] in cluster_ids]
    
    logger.info(f"Node simulator starting with {len(clusters)} cluster(s)")
    
    # Create nodes
    nodes = []
    for cluster in clusters:
        cluster_id = cluster['id']
        gateway_id = cluster['gateway_id']
        node_list = cluster.get('nodes', [])
        
        # Generate node IDs if not specified
        if not node_list:
            node_list = [f"{cluster_id}-NODE-{i:03d}" for i in range(1, args.nodes_per_cluster + 1)]
        
        gateway_url = f"http://{args.gateway_host}:{args.gateway_port}"
        
        for node_id in node_list:
            node = Node(node_id, cluster_id, cluster, gateway_url)
            nodes.append(node)
            logger.info(f"Created node {node_id} in cluster {cluster_id}")
    
    logger.info(f"Total nodes: {len(nodes)}")
    
    # Run nodes
    import threading
    
    threads = []
    for node in nodes:
        thread = threading.Thread(target=node.run, args=(args.interval,))
        thread.daemon = True
        thread.start()
        threads.append(thread)
    
    # Wait for all threads
    for thread in threads:
        thread.join()


if __name__ == "__main__":
    main()
