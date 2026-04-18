"""
Node Simulator for Hierarchical Edge Architecture

Simulates multiple edge nodes across clusters, each sending audio data to their assigned gateway via WiFi.
"""

import argparse
import logging
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import requests
import yaml

# Allow running from any directory
sys.path.insert(0, str(Path(__file__).parent))
from buffer import LocalBuffer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("node_simulator")


class Node:
    """Simulates a single edge node"""
    
    def __init__(self, node_id: str, cluster_id: str, cluster_config: Dict, gateway_url: str, audio_dir: Optional[Path] = None):
        self.node_id = node_id
        self.cluster_id = cluster_id
        self.gateway_url = gateway_url
        self.location = cluster_config.get("location", {})
        self.audio_dir = audio_dir
        self.buffer = LocalBuffer(f"buffer_{node_id}.csv")
        self.audio_count = 0
        self.retry_count = 0
        self.max_retries = 5
        
    def get_audio_file(self) -> Optional[Path]:
        """Get a random audio file from the audio directory"""
        if not self.audio_dir or not self.audio_dir.exists():
            return None
        
        audio_files = list(self.audio_dir.glob("*.wav"))
        if not audio_files:
            return None
        
        return random.choice(audio_files)
    
    def send_audio(self, audio_path: Path) -> bool:
        """Send audio file to gateway via WiFi"""
        try:
            with open(audio_path, 'rb') as f:
                files = {'audio': (audio_path.name, f, 'audio/wav')}
                data = {
                    'node_id': self.node_id,
                    'cluster_id': self.cluster_id,
                    'timestamp': datetime.now(tz=timezone.utc).isoformat(),
                }
                
                response = requests.post(
                    self.gateway_url,
                    files=files,
                    data=data,
                    timeout=30
                )
                
                if response.status_code == 200:
                    logger.info(f"{self.node_id}: Audio sent successfully ({audio_path.name})")
                    self.retry_count = 0
                    return True
                else:
                    logger.warning(f"{self.node_id}: Gateway returned {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"{self.node_id}: Send failed: {e}")
            return False
    
    def run(self, interval: float = 5.0):
        """Run node simulation loop"""
        logger.info(f"{self.node_id}: Starting node in cluster {self.cluster_id}")
        logger.info(f"{self.node_id}: Gateway URL: {self.gateway_url}")
        logger.info(f"{self.node_id}: Audio dir: {self.audio_dir}")
        
        while True:
            audio_path = self.get_audio_file()
            
            if audio_path:
                success = self.send_audio(audio_path)
                
                if success:
                    self.audio_count += 1
                else:
                    # Buffer audio metadata for retry
                    self.buffer.add({
                        "node_id": self.node_id,
                        "cluster_id": self.cluster_id,
                        "audio_file": str(audio_path),
                        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
                    })
                    self.retry_count += 1
                    
                    if self.retry_count >= self.max_retries:
                        logger.warning(f"{self.node_id}: Max retries reached, skipping audio")
                        self.retry_count = 0
            else:
                logger.warning(f"{self.node_id}: No audio files available")
            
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
    parser.add_argument("--audio-dir", type=Path, default=Path("./recordings"), help="Directory with audio files")
    
    args = parser.parse_args()
    
    # Load cluster configuration
    config = load_clusters(args.config)
    clusters = config.get("clusters", [])
    
    # Filter clusters if specified
    if args.clusters:
        cluster_ids = args.clusters.split(',')
        clusters = [c for c in clusters if c['id'] in cluster_ids]
    
    logger.info(f"Node simulator starting with {len(clusters)} cluster(s)")
    logger.info(f"Audio directory: {args.audio_dir}")
    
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
            node = Node(node_id, cluster_id, cluster, gateway_url, args.audio_dir)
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
