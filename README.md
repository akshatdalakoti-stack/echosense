# 🦉 EchoSense

**Real-time, longitudinal biodiversity monitoring** at the edge. EchoSense measures the pulse of ecosystems by capturing, identifying, and analyzing wildlife soundscapes in remote environments.

![EchoSense Demonstration](docs/images/demo.gif)

---

## Quickstart: Nainital Cluster 

EchoSense is currently configured for a 3-node deployment in the **Kumaon Himalayas, Uttarakhand**.

1.  **Deploy Stack**:
    ```bash
    ./run_demo
    ```
    *Handles venv, dependencies (BirdNET), DB reset, and 3-node registration.*

2.  **Monitor Dashboard**:
    Open [http://127.0.0.1:8000/dashboard/index.html](http://127.0.0.1:8000/dashboard/index.html).

3.  **Deploy Live**:
    Use `./run_app` to watch `edge/recordings/` for real `.wav` files.

---

## Architecture & Scale

### System Architecture Diagram
![System Architecture Diagram](docs/images/architecture.png)

### 1. Zero-Config Node Auto-Registration
Nodes are "plug-and-play." When a new field node transmits its first payload, the backend instantly creates its identity and map location using GPS metadata embedded in the stream. No manual database entry is required.

### 2. 22-Byte LoRa Binary Protocol
We utilize a custom bit-packed binary format to transmit rich detection data in just 22 bytes. This minimizes radio airtime, maximizes battery life, and enables massive sensor density without packet collisions.
> [!IMPORTANT]
> The current protocol mapping supports 20+ specialized Himalayan bird species (e.g., Himalayan Bulbul, Kalij Pheasant).

### 3. Edge Intelligence (BirdNET + VAD)
- **Voice Activity Detection**: Filters wind/rain noise before inference.
- **On-Device Inference**: Runs BirdNET CNN natively on the hardware.
- **Local SQLite Buffering**: If connectivity fails, nodes buffer detections locally and "flush" them chronologically upon reconnection.

---

## Manual PC Setup ("Legit Mode")

For granular control or running components independently:
1.  **Initialize**: `python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt`
2.  **Start Backend**: `uvicorn backend.main:app --port 8000`
3.  **Start Field Node**:
    ```bash
    cd edge
    python3 simulator.py --low-bandwidth --watch --device-id SITE-01 --lat 29.39 --lng 79.45
    ```
4.  **Process Audio**: Drop `.wav` files into `edge/recordings/`.

---

## Hardware Roadmap: Transition to ESP32

The next phase of EchoSense shifts from PC-based simulation to **Production Field Hardware**.

- **Hardware Target**: **ESP32-S3** with integrated AI acceleration and LoRa/Wi-Fi mesh support.
- **Inference Strategy**: Transition from `birdnetlib` to **BirdNET-Lite** (TFLite Micro) optimized for Xtensa cores.
- **Ultra-Low Power**: Implementation of deep-sleep cycles (uA-level draw) between acoustic sampling windows.
- **Mesh Networking**: ESP-NOW or LoRaWAN mesh for intra-forest communication backholing to a single cellular gateway.

---

## Project Layout
- `backend/`: FastAPI + SQLA ecosystem health engine.
- `edge/`: BirdNET inference, VAD, and 22-byte packing logic.
- `dashboard/`: Leaflet heatmaps & Chart.js biodiversity analytics.
- `docs/`: Dedicated folder for technical specifications and project media.

> [!IMPORTANT]
> Dont forget to check out docs/images !!!

[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/MRKLRW_0)
[![Work in MakeCode](https://classroom.github.com/assets/work-in-make-code-8824cc13a1a3f34ffcd245c82f0ae96fdae6b7d554b6539aec3a03a70825519c.svg)](https://classroom.github.com/online_ide?assignment_repo_id=23471161&assignment_repo_type=AssignmentRepo)

*by Team Dugtrio + 1*
