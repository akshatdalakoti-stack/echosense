"""
LoRa Simulation Layer for Hierarchical Edge Architecture

Simulates realistic LoRa behavior including:
- Bandwidth throttling
- Latency injection
- Packet loss
- Frequency-specific interference
- Queue management
"""

import time
import random
import threading
from typing import Dict, Optional, Callable
from dataclasses import dataclass
from collections import deque


@dataclass
class LoRaConfig:
    """LoRa configuration for a cluster"""
    frequency: float  # MHz
    bandwidth: int  # bits per second
    power: int  # dBm
    latency: int  # milliseconds
    packet_loss: float  # probability 0-1


class LoRaSimulator:
    """Simulates LoRa communication behavior"""
    
    def __init__(self, config: LoRaConfig):
        self.config = config
        self.queue = deque()
        self.lock = threading.Lock()
        self.last_send_time = 0
        self.bytes_sent = 0
        self.window_start = time.time()
        self.window_bytes = 0
        
    def send(self, data: bytes, callback: Optional[Callable] = None) -> bool:
        """
        Send data through LoRa simulation
        
        Returns True if sent successfully, False if dropped due to packet loss
        """
        # Simulate packet loss
        if random.random() < self.config.packet_loss:
            return False
            
        # Calculate bandwidth throttling
        packet_size = len(data)
        now = time.time()
        
        with self.lock:
            # Reset bandwidth window every second
            if now - self.window_start >= 1.0:
                self.window_start = now
                self.window_bytes = 0
            
            # Check bandwidth limit
            if self.window_bytes + packet_size > self.config.bandwidth:
                # Wait for next bandwidth window
                wait_time = 1.0 - (now - self.window_start)
                if wait_time > 0:
                    time.sleep(wait_time)
                    self.window_start = time.time()
                    self.window_bytes = 0
            
            # Simulate latency
            latency = random.uniform(self.config.latency * 0.5, self.config.latency * 1.5)
            time.sleep(latency / 1000.0)  # Convert to seconds
            
            # Update bandwidth tracking
            self.window_bytes += packet_size
            self.bytes_sent += packet_size
            
            # Call callback if provided
            if callback:
                callback(data)
                
            return True
    
    def get_stats(self) -> Dict:
        """Get transmission statistics"""
        return {
            "bytes_sent": self.bytes_sent,
            "bandwidth_used": self.config.bandwidth,
            "packet_loss_rate": self.config.packet_loss,
            "avg_latency_ms": self.config.latency,
        }


def load_lora_config(cluster_config: Dict) -> LoRaConfig:
    """Load LoRa configuration from cluster config"""
    lora_params = cluster_config.get("lora", {})
    return LoRaConfig(
        frequency=lora_params.get("frequency", 865.0),
        bandwidth=lora_params.get("bandwidth", 50),
        power=lora_params.get("power", 14),
        latency=lora_params.get("latency", 2000),
        packet_loss=lora_params.get("packet_loss", 0.05),
    )


def simulate_interference(frequency1: float, frequency2: float) -> float:
    """
    Simulate frequency interference between two LoRa channels
    
    Returns additional packet loss probability (0-1)
    """
    freq_diff = abs(frequency1 - frequency2)
    
    # Close frequencies have more interference
    if freq_diff < 0.1:
        return 0.1  # High interference
    elif freq_diff < 0.3:
        return 0.05  # Medium interference
    else:
        return 0.0  # No interference
