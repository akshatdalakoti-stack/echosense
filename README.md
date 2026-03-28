# 🌿 EchoSense

*A real-time, longitudinal biodiversity monitoring platform designed to measure the pulse of ecosystems through sound.*

[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/AcmwgnIU)

---

## The Vision

Biodiversity is collapsing faster than we can measure it. Traditional wildlife surveys are expensive, infrequent, geographically sparse, and completely disruptive to the habitats being observed.

**EchoSense** flips the script by deeply integrating continuous, non-invasive acoustic monitoring. It uses a network of ultra-low-power, offline-first IoT field devices to capture the acoustic environment—the calls of birds, frogs, bats, and mammals—and translates those massive continuous audio feeds into structured ecological data. 

With EchoSense, a single microphone can detect dozens of species over 24 hours without any human presence, streaming detection records safely back to a centralised tracking backend, bringing a real-time understanding of what species are present, when they are active, and how populations shift over seasons.

### Architecture Highlights

- **Edge-First Intelligence**: Devices wake up, capture exact audio windows, apply Voice Activity Detection (VAD) to ignore wind/rain, execute a BirdNET/CNN classification natively on the edge, and return strictly what matters: the detected species and confidence rate.
- **Low-Bandwidth Resiliency**: Built for remote environments, EchoSense natively supports LoRa/NB-IoT 22-byte binary packet packing to send detections over narrow bands. On network failure, a deterministic SQLite/CSV local buffer stores records locally and identically replays them securely upon reconnection.
- **Robust Ingestion**: A stateless FastAPI REST backend digests incoming detections, rejecting malicious low-confidence requests and natively ignoring duplicate intersecting logs utilizing composite structural Unique Constraints out-of-the-box.
- **Analytical Prowess**: Converts raw telemetry into Shannon Diversity Indexes, Site Richness aggregations, and Activity Curves.

---

### Comparison Matrix

| Dimension | Legacy Manual Surveys | EchoSense Infrastructure |
|---|---|---|
| **Persistence** | Paper/field notes, delayed entry | Local SQLite buffer + durable SQL database |
| **Data Latency** | Days/weeks | Seconds/minutes end-to-end |
| **Error Rate** | High operator variance | Deterministic preprocessing + validation |
| **Operational Cost** | High personnel/time | Upfront hardware + ultra-low per-sample cost |

---

## Getting Started

### Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run the ingestion layer and API
uvicorn backend.main:app --reload --port 8000
```

### Edge Simulator

Test the end-to-end pipeline without needing a physical IoT device.

```bash
cd edge
python3 -m venv venv
source venv/bin/activate
pip install requests numpy birdnetlib webrtcvad

# Run the device simulator on Demo Mode (Fake Audio generated iteratively)
# Pack records into ultra-compressed 22-byte LoRa payloads via --low-bandwidth
python3 simulator.py --demo --low-bandwidth --watch
```

---

*Built by Team Dugtrio + 1*
