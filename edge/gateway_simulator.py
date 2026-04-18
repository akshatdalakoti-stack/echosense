"""
Gateway Simulator for Hierarchical Edge Architecture

Simulates cluster gateways that receive data from nodes, run heavier models,
and forward to the central server.
"""

import argparse
import json
import logging
import random
import sys
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional

import requests
import yaml
from flask import Flask, request, jsonify

from lora_simulator import load_lora_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("gateway_simulator")

# Demo species for heavier model re-inference
_DEMO_SPECIES = [
    "Pycnonotus leucogenys",
    "Urocissa erythroryncha",
    "Eumyias thalassinus",
    "Turdus boulboul",
    "Lophura leucomelanos",
]


class Gateway:
    """Simulates a single cluster gateway"""
    
    def __init__(self, cluster_config: Dict, server_url: str):
        self.cluster_id = cluster_config['id']
        self.gateway_id = cluster_config['gateway_id']
        self.server_url = server_url
        self.location = cluster_config.get("location", {})
        self.lora_config = load_lora_config(cluster_config)
        self.detections_buffer: List[Dict] = []
        self.detection_count = 0
        self.forwarded_count = 0
        self.failed_count = 0
        
    def receive_detection(self, detection: Dict) -> Dict:
        """Receive detection from node"""
        logger.info(f"{self.gateway_id}: Received from {detection.get('node_id')}")
        
        # Add gateway metadata
        detection['gateway_id'] = self.gateway_id
        detection['cluster_id'] = self.cluster_id
        detection['gateway_timestamp'] = datetime.now(tz=timezone.utc).isoformat()
        
        # Run heavier model for low-confidence detections
        if detection.get('confidence', 0) < 0.7:
            detection = self.run_heavier_model(detection)
        
        self.detections_buffer.append(detection)
        self.detection_count += 1
        
        return detection
    
    def run_heavier_model(self, detection: Dict) -> Dict:
        """Simulate running heavier model for low-confidence detections"""
        logger.info(f"{self.gateway_id}: Running heavier model for low-confidence detection")
        
        # Simulate processing time
        time.sleep(random.uniform(0.5, 1.5))
        
        # Potentially improve confidence
        current_conf = detection.get('confidence', 0)
        improved_conf = min(0.95, current_conf + random.uniform(0.05, 0.15))
        detection['confidence'] = round(improved_conf, 4)
        detection['reprocessed'] = True
        
        return detection
    
    def forward_to_server(self, detection: Dict) -> bool:
        """Forward detection to central server"""
        try:
            response = requests.post(
                self.server_url,
                json=detection,
                timeout=10
            )
            if response.status_code == 200:
                logger.info(f"{self.gateway_id}: Forwarded to server successfully")
                self.forwarded_count += 1
                return True
            else:
                logger.warning(f"{self.gateway_id}: Server returned {response.status_code}")
                self.failed_count += 1
                return False
        except Exception as e:
            logger.error(f"{self.gateway_id}: Forward failed: {e}")
            self.failed_count += 1
            return False
    
    def flush_buffer(self):
        """Flush buffered detections to server"""
        if not self.detections_buffer:
            return
        
        logger.info(f"{self.gateway_id}: Flushing {len(self.detections_buffer)} detections")
        
        for detection in self.detections_buffer:
            self.forward_to_server(detection)
        
        self.detections_buffer.clear()
    
    def get_stats(self) -> Dict:
        """Get gateway statistics"""
        return {
            "gateway_id": self.gateway_id,
            "cluster_id": self.cluster_id,
            "detection_count": self.detection_count,
            "forwarded_count": self.forwarded_count,
            "failed_count": self.failed_count,
            "buffer_size": len(self.detections_buffer),
            "lora_config": {
                "frequency": self.lora_config.frequency,
                "bandwidth": self.lora_config.bandwidth,
                "power": self.lora_config.power,
            }
        }


class GatewayServer:
    """Flask server to receive node detections"""
    
    def __init__(self, gateway: Gateway, port: int):
        self.gateway = gateway
        self.port = port
        self.app = Flask(__name__)
        self.setup_routes()
        
    def setup_routes(self):
        @self.app.route('/detections', methods=['POST'])
        def receive_detection():
            detection = request.json
            processed = self.gateway.receive_detection(detection)
            return jsonify({"status": "received", "detection": processed}), 200
        
        @self.app.route('/stats', methods=['GET'])
        def get_stats():
            return jsonify(self.gateway.get_stats()), 200
        
        @self.app.route('/flush', methods=['POST'])
        def flush():
            self.gateway.flush_buffer()
            return jsonify({"status": "flushed"}), 200
    
    def run(self):
        logger.info(f"{self.gateway.gateway_id}: Starting gateway server on port {self.port}")
        self.app.run(host='0.0.0.0', port=self.port, debug=False)


def load_clusters(config_path: str) -> Dict:
    """Load cluster configuration from YAML"""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def main():
    parser = argparse.ArgumentParser(description="Gateway Simulator for Hierarchical Edge Architecture")
    parser.add_argument("--config", required=True, help="Path to clusters.yaml")
    parser.add_argument("--cluster", help="Specific cluster ID to run (default: all)")
    parser.add_argument("--server-url", default="http://localhost:8000/api/gateway/detections", help="Server URL")
    parser.add_argument("--port", type=int, default=9001, help="Gateway port")
    parser.add_argument("--auto-flush", type=int, default=10, help="Auto-flush interval in seconds")
    
    args = parser.parse_args()
    
    # Load cluster configuration
    config = load_clusters(args.config)
    clusters = config.get("clusters", [])
    
    # Filter cluster if specified
    if args.cluster:
        clusters = [c for c in clusters if c['id'] == args.cluster]
    
    logger.info(f"Gateway simulator starting with {len(clusters)} cluster(s)")
    
    # Create gateways
    gateways = []
    for cluster in clusters:
        gateway = Gateway(cluster, args.server_url)
        gateways.append(gateway)
        logger.info(f"Created gateway {gateway.gateway_id} for cluster {gateway.cluster_id}")
    
    # Start Flask servers
    import threading
    
    threads = []
    for i, gateway in enumerate(gateways):
        port = args.port + i
        server = GatewayServer(gateway, port)
        thread = threading.Thread(target=server.run)
        thread.daemon = True
        thread.start()
        threads.append(thread)
        logger.info(f"Gateway {gateway.gateway_id} listening on port {port}")
    
    # Auto-flush loop
    while True:
        time.sleep(args.auto_flush)
        for gateway in gateways:
            gateway.flush_buffer()
            stats = gateway.get_stats()
            logger.info(f"{gateway.gateway_id} stats: {stats}")


if __name__ == "__main__":
    main()
