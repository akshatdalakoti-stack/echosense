"""
Gateway Simulator for Hierarchical Edge Architecture

Simulates cluster gateways that receive audio from nodes, run BirdNET,
and forward results to the central server via LoRa simulation.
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
from tempfile import NamedTemporaryFile

import requests
import yaml
from flask import Flask, request, jsonify

from lora_simulator import LoRaSimulator, load_lora_config

# MQTT support for NIOT compliance
try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False
    logger = logging.getLogger("gateway_simulator")
    logger.warning("MQTT not available, using HTTP only")

# Allow running from any directory
sys.path.insert(0, str(Path(__file__).parent))
from buffer import LocalBuffer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("gateway_simulator")

# BirdNET imports (optional, fail gracefully)
try:
    from birdnetlib import Recording
    from birdnetlib.analyzer import Analyzer
    BIRDNET_AVAILABLE = True
except ImportError:
    BIRDNET_AVAILABLE = False
    logger.warning("BirdNET not available, using fake detections")


class Gateway:
    """Simulates a single cluster gateway"""
    
    def __init__(self, cluster_config: Dict, server_url: str, mqtt_broker: Optional[str] = None, mqtt_port: int = 1883):
        self.cluster_id = cluster_config['id']
        self.gateway_id = cluster_config['gateway_id']
        self.server_url = server_url
        self.location = cluster_config.get("location", {})
        self.lora_config = load_lora_config(cluster_config)
        self.lora_sim = LoRaSimulator(self.lora_config)
        self.detections_buffer: List[Dict] = []
        self.buffer = LocalBuffer(f"buffer_{self.gateway_id}.csv")
        self.detection_count = 0
        self.forwarded_count = 0
        self.failed_count = 0
        
        # Initialize BirdNET analyzer if available
        self.analyzer = None
        if BIRDNET_AVAILABLE:
            try:
                self.analyzer = Analyzer()
                logger.info(f"{self.gateway_id}: BirdNET analyzer initialized")
            except Exception as e:
                logger.warning(f"{self.gateway_id}: Failed to initialize BirdNET: {e}")
        
        # Initialize MQTT client if available
        self.mqtt_client = None
        if MQTT_AVAILABLE and mqtt_broker:
            try:
                self.mqtt_client = mqtt.Client()
                self.mqtt_client.connect(mqtt_broker, mqtt_port, 60)
                self.mqtt_client.loop_start()
                logger.info(f"{self.gateway_id}: MQTT client connected to {mqtt_broker}:{mqtt_port}")
            except Exception as e:
                logger.warning(f"{self.gateway_id}: Failed to connect MQTT: {e}")
        
    def process_audio(self, audio_file: NamedTemporaryFile, node_id: str, timestamp: str) -> List[Dict]:
        """Process audio file with BirdNET"""
        logger.info(f"{self.gateway_id}: Processing audio from {node_id}")
        
        detections = []
        
        if self.analyzer:
            try:
                recording = Recording(
                    audio_file.name,
                    lat=self.location.get("lat", 0.0),
                    lon=self.location.get("lng", 0.0),
                    date=datetime.now(tz=timezone.utc),
                    min_conf=0.3
                )
                
                result = self.analyzer.analyze(recording)
                
                for det in result:
                    detections.append({
                        "node_id": node_id,
                        "cluster_id": self.cluster_id,
                        "gateway_id": self.gateway_id,
                        "species": det["common_name"],
                        "confidence": det["confidence"],
                        "timestamp": timestamp,
                        "latitude": self.location.get("lat", 0.0),
                        "longitude": self.location.get("lng", 0.0),
                        "battery_pct": random.randint(80, 100),
                        "temp_c": random.randint(20, 35),
                    })
                
                logger.info(f"{self.gateway_id}: BirdNET found {len(detections)} detection(s)")
            except Exception as e:
                logger.error(f"{self.gateway_id}: BirdNET analysis failed: {e}")
                # Fall back to fake detection
                detections = [self.generate_fake_detection(node_id, timestamp)]
        else:
            # Fake detection if BirdNET not available
            detections = [self.generate_fake_detection(node_id, timestamp)]
        
        return detections
    
    def generate_fake_detection(self, node_id: str, timestamp: str) -> Dict:
        """Generate fake detection for demo/testing"""
        fake_species = [
            "Pycnonotus leucogenys",
            "Urocissa erythroryncha",
            "Eumyias thalassinus",
            "Turdus boulboul",
            "Lophura leucomelanos",
        ]
        
        return {
            "node_id": node_id,
            "cluster_id": self.cluster_id,
            "gateway_id": self.gateway_id,
            "species": random.choice(fake_species),
            "confidence": round(random.uniform(0.7, 0.95), 4),
            "timestamp": timestamp,
            "latitude": self.location.get("lat", 0.0),
            "longitude": self.location.get("lng", 0.0),
            "battery_pct": random.randint(80, 100),
            "temp_c": random.randint(20, 35),
        }
    
    def forward_to_server(self, detection: Dict) -> bool:
        """Forward detection to central server via LoRa simulation"""
        # Try MQTT first if available
        if self.mqtt_client:
            try:
                topic = f"echosense/detections/{self.cluster_id}"
                self.mqtt_client.publish(topic, json.dumps(detection))
                logger.info(f"{self.gateway_id}: Published to MQTT {topic}")
                self.forwarded_count += 1
                return True
            except Exception as e:
                logger.warning(f"{self.gateway_id}: MQTT publish failed: {e}, falling back to HTTP")
        
        # Fallback to HTTP with LoRa simulation
        payload = json.dumps(detection).encode('utf-8')
        
        def callback(data):
            try:
                response = requests.post(
                    self.server_url,
                    json=json.loads(data.decode('utf-8')),
                    timeout=10
                )
                if response.status_code == 200:
                    logger.info(f"{self.gateway_id}: Forwarded to server successfully")
                    return True
                else:
                    logger.warning(f"{self.gateway_id}: Server returned {response.status_code}")
                    return False
            except Exception as e:
                logger.error(f"{self.gateway_id}: Forward failed: {e}")
                return False
        
        success = self.lora_sim.send(payload, callback)
        
        if success:
            self.forwarded_count += 1
        else:
            logger.warning(f"{self.gateway_id}: Packet lost (LoRa simulation)")
            self.buffer.add(detection)
            self.failed_count += 1
        
        return success
    
    def flush_buffer(self):
        """Flush buffered detections to server with exponential backoff"""
        buffered = self.buffer.get_all()
        if not buffered:
            return
        
        logger.info(f"{self.gateway_id}: Flushing {len(buffered)} buffered detections")
        
        for detection in buffered:
            # Exponential backoff retry
            for attempt in range(5):
                if self.forward_to_server(detection):
                    self.buffer.remove(detection)
                    break
                wait_time = 2 ** attempt  # 1s, 2s, 4s, 8s, 16s
                time.sleep(wait_time)
    
    def get_stats(self) -> Dict:
        """Get gateway statistics"""
        return {
            "gateway_id": self.gateway_id,
            "cluster_id": self.cluster_id,
            "detection_count": self.detection_count,
            "forwarded_count": self.forwarded_count,
            "failed_count": self.failed_count,
            "buffer_size": len(self.buffer.get_all()) if self.buffer else 0,
            "lora_config": {
                "frequency": self.lora_config.frequency,
                "bandwidth": self.lora_config.bandwidth,
                "power": self.lora_config.power,
            }
        }


class GatewayServer:
    """Flask server to receive audio from nodes"""
    
    def __init__(self, gateway: Gateway, port: int):
        self.gateway = gateway
        self.port = port
        self.app = Flask(__name__)
        self.setup_routes()
        
    def setup_routes(self):
        @self.app.route('/detections', methods=['POST'])
        def receive_audio():
            """Receive audio file from node"""
            if 'audio' not in request.files:
                return jsonify({"error": "No audio file provided"}), 400
            
            audio_file = request.files['audio']
            node_id = request.form.get('node_id')
            cluster_id = request.form.get('cluster_id')
            timestamp = request.form.get('timestamp')
            
            if not node_id or not timestamp:
                return jsonify({"error": "Missing metadata"}), 400
            
            logger.info(f"{self.gateway.gateway_id}: Received audio from {node_id}")
            
            # Save audio to temp file and process
            with NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                audio_file.save(temp_file.name)
                
                # Process audio with BirdNET
                detections = self.gateway.process_audio(temp_file, node_id, timestamp)
                
                # Forward each detection to server
                for detection in detections:
                    self.gateway.forward_to_server(detection)
                    self.gateway.detection_count += 1
                
                return jsonify({
                    "status": "processed",
                    "detections": len(detections),
                    "gateway_id": self.gateway.gateway_id
                }), 200
        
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
    parser.add_argument("--mqtt-broker", help="MQTT broker address (e.g., localhost)")
    parser.add_argument("--mqtt-port", type=int, default=1883, help="MQTT broker port")
    
    args = parser.parse_args()
    
    # Load cluster configuration
    config = load_clusters(args.config)
    clusters = config.get("clusters", [])
    
    # Filter cluster if specified
    if args.cluster:
        clusters = [c for c in clusters if c['id'] == args.cluster]
    
    logger.info(f"Gateway simulator starting with {len(clusters)} cluster(s)")
    if args.mqtt_broker:
        logger.info(f"MQTT broker: {args.mqtt_broker}:{args.mqtt_port}")
    
    # Create gateways
    gateways = []
    for cluster in clusters:
        gateway = Gateway(cluster, args.server_url, args.mqtt_broker, args.mqtt_port)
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
