# 🦉 EchoSense

A real-time, longitudinal biodiversity monitoring platform designed to measure the pulse of ecosystems through sound.

### Overview

EchoSense leverages ultra-low-power IoT acoustic sensors and tiny-ML (BirdNET on the Edge) to continuously monitor wildlife presence without human disturbance. By compressing detections into 22-byte LoRa payloads, the system provides live ecosystem analytics—phenology, activity curves, and biodiversity indexes—from the most remote habitats on earth.

---

## Technical Architecture

The EchoSense system is structured into three primary components, each designed for high resilience and low-power operation:

### 1. Edge Intelligence (Acoustic Field Devices)

The edge layer comprises field-robust devices that perform on-site inference to minimize data transmission costs.

- **Audio Acquisition & Preprocessing**: Captures raw audio and applies Voice Activity Detection (VAD) to filter out ambient noise (wind, rain) before initiating heavy computation.
- **On-Device Inference**: Utilizes BirdNET (CNN-based classification) to identify species natively on the hardware.
- **Resilient Transmission**: Detections are packed into an ultra-compressed **22-byte binary payload**, optimized for LoRa or NB-IoT networks.
- **Offline Buffering**: When connectivity is lost, an on-device SQLite buffer stores records and replays them chronologically upon reconnection.

### 2. Backend Ingestion & Processing

The backend is a high-throughput FastAPI service designed to handle hundreds of concurrent field device streams.

- **Payload Decoding**: Decodes the 22-byte binary streams into structured detection records.
- **Validation & Idempotency**: Implements strict confidence thresholds and composite unique constraints to prevent duplicate data entry.
- **Ecological Analytics Engine**: Computes high-level biodiversity metrics including Shannon Index, Species Richness, and temporal Phenology tracking.

### 3. Monitoring Dashboard

A functional, light-themed interface that visualizes complex ecosystem health metrics in real-time.

- **Interactive Map**: A full-viewport spatial overview of detection densities via heatmaps.
- **Floating HUD**: Centralized metrics for Ecosystem Health (Shannon Index), Richness, and Total Detections.
- **Node & Species Logs**: Streamlined, floating side panels for tracking field node status and chronological detection logs.
- **Deep-Dive Analytics**: Access seasonal phenology and annual intensity heatmaps for each species.

---

## Prerequisites & Installation

To run the EchoSense full stack, ensure your environment meets the following requirements:

- **Operating System**: Linux (Ubuntu 20.04+ recommended) or macOS.
- **Python Version**: **Python 3.8 or higher is required.**
- **Hardware Integration**: If running live inference, ensure a microphone is connected or audio files are provided in the recordings directory.

### Quickstart

1.  **Clone the Repository**:
    ```bash
    git clone [repository-url]
    cd wtc-round-2-group-3-dugtrio-1
    ```

2.  **Run the Dashboard Demo (Instant Data)**:
    This mode populates the dashboard with realistic simulated detections and phenology analytics to demonstrate the UI immediately.
    ```bash
    ./run_demo
    ```
    Access the dashboard at: `http://127.0.0.1:8000/dashboard/index.html`

3.  **Live Application Mode (Real Audio Inference)**:
    To run the actual acoustic pipeline including VAD and BirdNET inference:
    ```bash
    ./run_app
    ```
    Drop `.wav` audio files into the `edge/recordings/` directory to trigger the end-to-end processing.

### Simulating a Multi-Node Network

To demonstrate a full mesh network in your terminal, you can run multiple instances of the simulator with unique IDs and locations:

```bash
# Terminal 1: Node in the Valley
./run_demo --device-id VALLEY-01 --lat 13.08 --lng 77.59

# Terminal 2: Node on the Ridge
./run_demo --device-id RIDGE-02 --lat 13.12 --lng 77.62
```
Each node will automatically register and appear on the dashboard map.

---

## Project Structure

- `backend/`: FastAPI application, database logic, and analytical routes.
- `edge/`: Simulator and edge inference scripts for BirdNET integration.
- `dashboard/`: Frontend visualization assets and Leaflet-based mapping.
- `docs/`: Documentation assets and demonstration media.

---

*Architected by Team Dugtrio + 1 for the WTC Hackathon 2026*
