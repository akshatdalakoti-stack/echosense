"""
YAML Configuration Validation

Validates cluster configuration file for hierarchical edge architecture.
"""

import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional

import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger("validate_config")


# India LoRa frequency bands (865-867 MHz)
INDIA_LORA_MIN_FREQ = 865.0
INDIA_LORA_MAX_FREQ = 867.0


def validate_cluster_config(config_path: str) -> List[str]:
    """Validate cluster configuration and return list of errors"""
    errors = []
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        errors.append(f"Configuration file not found: {config_path}")
        return errors
    except yaml.YAMLError as e:
        errors.append(f"Invalid YAML: {e}")
        return errors
    
    # Check top-level structure
    if "clusters" not in config:
        errors.append("Missing 'clusters' key in configuration")
        return errors
    
    clusters = config["clusters"]
    if not isinstance(clusters, list):
        errors.append("'clusters' must be a list")
        return errors
    
    if len(clusters) == 0:
        errors.append("No clusters defined")
        return errors
    
    # Track used IDs for uniqueness check
    cluster_ids = set()
    gateway_ids = set()
    node_ids = set()
    
    for i, cluster in enumerate(clusters):
        cluster_num = i + 1
        
        # Check required fields
        if "id" not in cluster:
            errors.append(f"Cluster {cluster_num}: Missing 'id' field")
            continue
        
        cluster_id = cluster["id"]
        if cluster_id in cluster_ids:
            errors.append(f"Cluster {cluster_num}: Duplicate cluster_id '{cluster_id}'")
        cluster_ids.add(cluster_id)
        
        if "gateway_id" not in cluster:
            errors.append(f"Cluster {cluster_id}: Missing 'gateway_id' field")
            continue
        
        gateway_id = cluster["gateway_id"]
        if gateway_id in gateway_ids:
            errors.append(f"Cluster {cluster_id}: Duplicate gateway_id '{gateway_id}'")
        gateway_ids.add(gateway_id)
        
        if "location" not in cluster:
            errors.append(f"Cluster {cluster_id}: Missing 'location' field")
            continue
        
        location = cluster["location"]
        if "lat" not in location or "lng" not in location:
            errors.append(f"Cluster {cluster_id}: Location must have 'lat' and 'lng'")
        else:
            lat = location["lat"]
            lng = location["lng"]
            if not (-90 <= lat <= 90):
                errors.append(f"Cluster {cluster_id}: Invalid latitude {lat}")
            if not (-180 <= lng <= 180):
                errors.append(f"Cluster {cluster_id}: Invalid longitude {lng}")
        
        # Validate LoRa configuration
        if "lora_config" not in cluster:
            errors.append(f"Cluster {cluster_id}: Missing 'lora_config' field")
            continue
        
        lora_config = cluster["lora_config"]
        if "frequency" not in lora_config:
            errors.append(f"Cluster {cluster_id}: Missing 'frequency' in lora_config")
        else:
            freq = lora_config["frequency"]
            if not (INDIA_LORA_MIN_FREQ <= freq <= INDIA_LORA_MAX_FREQ):
                errors.append(
                    f"Cluster {cluster_id}: Frequency {freq}MHz not in India band "
                    f"({INDIA_LORA_MIN_FREQ}-{INDIA_LORA_MAX_FREQ} MHz)"
                )
        
        if "bandwidth" not in lora_config:
            errors.append(f"Cluster {cluster_id}: Missing 'bandwidth' in lora_config")
        else:
            bandwidth = lora_config["bandwidth"]
            if bandwidth <= 0:
                errors.append(f"Cluster {cluster_id}: Bandwidth must be positive")
        
        if "power" not in lora_config:
            errors.append(f"Cluster {cluster_id}: Missing 'power' in lora_config")
        else:
            power = lora_config["power"]
            if power < 0:
                errors.append(f"Cluster {cluster_id}: Power must be non-negative")
        
        # Validate nodes
        if "nodes" not in cluster:
            errors.append(f"Cluster {cluster_id}: Missing 'nodes' field")
            continue
        
        nodes = cluster["nodes"]
        if not isinstance(nodes, list):
            errors.append(f"Cluster {cluster_id}: 'nodes' must be a list")
            continue
        
        if len(nodes) == 0:
            errors.append(f"Cluster {cluster_id}: No nodes defined")
        
        for node_id in nodes:
            if node_id in node_ids:
                errors.append(f"Cluster {cluster_id}: Duplicate node_id '{node_id}' across clusters")
            node_ids.add(node_id)
    
    return errors


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate cluster configuration YAML")
    parser.add_argument("--config", required=True, help="Path to clusters.yaml")
    
    args = parser.parse_args()
    
    errors = validate_cluster_config(args.config)
    
    if errors:
        logger.error(f"Validation failed with {len(errors)} error(s):")
        for error in errors:
            logger.error(f"  - {error}")
        sys.exit(1)
    else:
        logger.info("Configuration is valid!")
        sys.exit(0)


if __name__ == "__main__":
    main()
