# 🦉 EchoSense

**Real-time biodiversity monitoring powered by AI — from the edge to the dashboard.**

EchoSense captures wildlife soundscapes, identifies bird species using BirdNET, and streams live detections to a React analytics dashboard. Optimised for the **Kumaon Himalayas, Uttarakhand** and deployable in minutes on a single Windows laptop.

[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/MRKLRW_0)

*by Team Dugtrio + 1*

---

## 📖 Table of Contents

1. [System Architecture](#system-architecture)
2. [Features](#features)
3. [Project Layout](#project-layout)
4. [Quickstart — One Click Launch](#quickstart--one-click-launch)
5. [Quickstart — Simulation Demo](#quickstart--simulation-demo)
6. [Two-Laptop Live Mode](#two-laptop-live-mode)
7. [API Reference](#api-reference)
8. [Edge Scripts Reference](#edge-scripts-reference)
9. [Hardware (ESP32)](#hardware-esp32)
10. [Configuration & Environment](#configuration--environment)
11. [Advanced Usage](#advanced-usage)

---

## 🏗 System Architecture

```
  EDGE LAYER                     SERVER (Laptop A)                DASHBOARD
  ──────────                     ─────────────────                ─────────
  Microphone / ESP32             FastAPI  (port 8000)
       │                               │
       │  POST /api/audio/ingest       │──► BirdNET inference
       │  (3-second WAV clip)          │──► SQLite DB (detections)
       │──────────────────────────────►│──► /api/detections
       │                               │──► /api/analytics/*          React SPA
       │  OR (simulator / LoRa)        │──► /api/devices              Leaflet map
       │  POST /api/detections (JSON)  │                               Chart.js
       │  POST /api/ingest/binary      │──► serve /dashboard/ ───────►
```

### Three deployment modes

| Mode | Edge | Transport | BirdNET |
|------|------|-----------|---------|
| **Live (single PC)** | PC mic via `laptop_b_sender.py` | HTTP multipart | Server-side |
| **Live (two laptops)** | Laptop B mic | HTTP over LAN/hotspot | Server-side |
| **Simulation / Demo** | `simulator.py` fake data | HTTP JSON | Fake detections |

---

## ✨ Features

- **Live Mic Recording** — Records 3-second audio clips every 20 seconds from any PC microphone.
- **Server-side BirdNET** — BirdNET AI runs on the server; the recorder needs only `sounddevice` + `requests`.
- **Voice Activity Detection** — RMS-based silence gate filters dead air before uploading.
- **Auto Device Registration** — New edge nodes are registered automatically on first contact.
- **22-byte LoRa Protocol** — Custom binary packing for low-bandwidth / LoRaWAN deployments (20 Kumaon species lookup table).
- **Offline Buffering** — Edge nodes buffer detections locally when the network is down and flush on reconnect.
- **MQTT / CoAP** — Optional broker-based ingestion paths.
- **React Dashboard** — Live species map (Leaflet), detection feed, Shannon diversity index, species richness charts (Chart.js).
- **REST API** — Full CRUD + CSV/GeoJSON export, timeline analytics, site diversity metrics.
- **One-click Launcher** — `RUN_LIVE.bat` starts everything and opens the browser automatically.

---

## 🗂 Project Layout

```
echosense/
├── RUN_LIVE.bat                  ← Double-click to launch everything
├── run_live.ps1                  ← Master launcher (called by the bat)
├── run_demo.ps1                  ← Windows simulation demo (fake data)
├── run_demo.sh                   ← Linux/macOS simulation demo
├── start_server.ps1              ← Start server only (Laptop A)
├── start_laptop_b.ps1            ← Start recorder on Laptop B (LAN mode)
├── start_recorder_local.ps1      ← Start recorder on the same PC as server
├── requirements.txt
│
├── backend/
│   ├── main.py                   ← FastAPI app, router registration, startup
│   ├── models.py                 ← SQLAlchemy models: Detection, Device, aggregates
│   ├── database.py               ← Engine, session factory, WAL mode
│   ├── routes/
│   │   ├── audio_ingest.py       ← POST /api/audio/ingest  (WAV → BirdNET → DB)
│   │   ├── detections.py         ← GET/POST /api/detections, /api/ingest/binary
│   │   ├── devices.py            ← GET/POST /api/devices
│   │   ├── analytics.py          ← /api/analytics/*, /api/species/timeline, diversity
│   │   ├── processing.py         ← /api/process/spectrogram, /api/process/classify
│   │   ├── transmission.py       ← Transmission metrics endpoints
│   │   └── mesh.py               ← Mesh/relay endpoints
│   ├── processing/
│   │   ├── classifier.py         ← ServerClassifier (BirdNET wrapper + post-processing)
│   │   └── mel_spectrogram.py    ← Mel spectrogram extraction
│   └── logic/
│       ├── aggregates.py         ← Hourly/daily/weekly/monthly rollups
│       ├── binary_parser.py      ← 22-byte LoRa packet decoder
│       ├── mqtt_subscriber.py    ← MQTT ingestion
│       └── coap_server.py        ← CoAP ingestion
│
├── edge/
│   ├── laptop_b_sender.py        ← Laptop B recorder (mic → WAV → POST)
│   ├── pc_recorder.py            ← Legacy PC recorder
│   ├── simulator.py              ← Simulation / real WAV file processor
│   ├── buffer.py                 ← Local offline buffer (SQLite)
│   ├── vad.py                    ← Voice Activity Detection helpers
│   ├── mesh.py                   ← Mesh networking (multi-node relay)
│   ├── echosense.ino             ← ESP32 firmware (C++)
│   └── mfcc_lite.h               ← Lightweight MFCC for ESP32
│
├── frontend/                     ← React + Vite source
│   └── src/                      ← Components, pages, API hooks
│
├── dashboard/                    ← Built React app (served by FastAPI)
│
└── data/
    ├── echosense.db              ← SQLite database (auto-created)
    └── clips/                    ← Saved WAV clips per device
```

---

## 🚀 Quickstart — One Click Launch

> **Requirements:** Python 3.10+, Node.js 18+, a working microphone.

1. Clone the repo and open the project folder.
2. **Double-click `RUN_LIVE.bat`**.

That's it. The script will automatically:

| Step | Action |
|------|--------|
| 1 | Create Python venv and install all dependencies |
| 2 | Install BirdNET (`birdnetlib`) and audio libs |
| 3 | Reset the database (fresh start) |
| 4 | Build the React dashboard |
| 5 | Start FastAPI server on `0.0.0.0:8000` |
| 6 | Wait until the server is healthy |
| 7 | Register 4 edge node locations |
| 8 | Start the mic recorder (3 s clips every 20 s) in a second window |
| 9 | Open `http://127.0.0.1:8000/dashboard/` in your browser |

**To stop:** Close the two console windows that open.

---

## 🎭 Quickstart — Simulation Demo

Runs without a microphone. Generates realistic fake detections for 3 Nainital-region nodes using weighted species distributions.

**Windows:**
```powershell
.\run_demo.ps1
```

**Linux / macOS:**
```bash
./run_demo.sh
```

Dashboard: `http://127.0.0.1:8000/dashboard/`

---

## 💻 Two-Laptop Live Mode

This PC acts as a **Wi-Fi hotspot** (IP `192.168.137.1`). Laptop B connects to the hotspot and streams audio clips over the LAN.

### Laptop A (this PC — server)
```powershell
.\start_server.ps1
```
Starts FastAPI on `0.0.0.0:8000`. Dashboard accessible at:
- Local: `http://127.0.0.1:8000/dashboard/`
- LAN: `http://192.168.137.1:8000/dashboard/`

### Laptop B (field recorder)
Copy `edge/laptop_b_sender.py` and `start_laptop_b.ps1` to Laptop B, then:
```powershell
.\start_laptop_b.ps1
```
Or run directly:
```powershell
python edge\laptop_b_sender.py --server-url http://192.168.137.1:8000 --device-id PC-EDGE-01
```

### Laptop B — all options
```
--server-url     Server endpoint      (default: http://192.168.137.1:8000)
--device-id      Node name            (default: PC-EDGE-01)
--lat / --lng    GPS coordinates      (default: 29.3919, 79.4542 — Nainital)
--cycle          Seconds per cycle    (default: 20)
--duration       Seconds to record    (default: 3)
--confidence     BirdNET threshold    (default: 0.3)
--skip-vad       Disable silence gate
--input-device   Sounddevice index    (see --list-devices)
--list-devices   List mics and exit
```

---

## 📡 API Reference

All endpoints are browsable at `http://127.0.0.1:8000/docs`.

### Audio Ingest (live pipeline)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/audio/ingest` | Upload WAV → BirdNET → save detections. Form fields: `file`, `device_id`, `latitude`, `longitude`, `battery_pct`, `temp_c`, `confidence_threshold` |

### Detections

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/detections` | Ingest JSON detection list |
| `POST` | `/api/ingest/binary` | Ingest 22-byte LoRa binary packet |
| `GET`  | `/api/detections` | Query detections (`?device_id=`, `?species=`, `?limit=`) |
| `GET`  | `/api/detections/today` | Count of today's detections |
| `GET`  | `/api/species` | Species list with detection counts |
| `GET`  | `/api/export?format=csv` | Download all detections as CSV |
| `GET`  | `/api/export?format=geojson` | Download as GeoJSON |

### Devices

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/devices` | Register a device |
| `GET`  | `/api/devices` | List all devices |

### Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/analytics/summary` | Overall summary stats |
| `GET`  | `/api/analytics/species/timeline` | Detections over time per species |
| `GET`  | `/api/analytics/sites/diversity` | Shannon index + richness per site |

---

## 🔵 Edge Scripts Reference

### `edge/laptop_b_sender.py` — Live Recorder
Records from PC microphone, applies VAD, POSTs 3-second WAV clips to server.
```bash
python edge/laptop_b_sender.py --server-url http://127.0.0.1:8000
```

### `edge/simulator.py` — Simulator / WAV Processor
Processes `.wav` files from a directory through BirdNET (or generates fake demo detections).
```bash
# Demo mode (fake detections)
python edge/simulator.py --demo --watch --device-id E-NK --lat 29.3919 --lng 79.4542

# Real WAV files
python edge/simulator.py --audio-dir ./recordings --server http://localhost:8000/api/detections

# Low-bandwidth LoRa binary mode
python edge/simulator.py --demo --low-bandwidth --device-id E-NK
```

### `edge/pc_recorder.py` — Legacy PC Recorder
Older recorder that targets `/api/process/classify`. Use `laptop_b_sender.py` instead for the live pipeline.

---

## 🔌 Hardware (ESP32)

Located in `esp32/` and `edge/echosense.ino`.

- **Board:** ESP32-S3 / WROOM-32
- **Microphone:** INMP441 I2S MEMS
- **Storage:** MicroSD (SPI)
- **Custom MFCC:** `edge/mfcc_lite.h` — lightweight C++ MFCC without DSP libraries

**Power duty cycle:**
1. Wake from deep sleep
2. Record 3 s of 16 kHz / 16-bit mono via I2S
3. RMS VAD check — if silent, return to sleep immediately
4. Connect Wi-Fi / NTP, POST detection to server
5. Write CSV backup to SD card
6. Deep sleep for 57 s (≈ 60 s total cycle)

Flash with PlatformIO (`esp32/platformio.ini`):
```bash
cd esp32
pio run --target upload
```

---

## ⚙ Configuration & Environment

| Variable | Default | Description |
|----------|---------|-------------|
| `MQTT_BROKER` | `localhost` | MQTT broker address |
| `MQTT_PORT` | `1883` | MQTT broker port |
| `MQTT_TOPIC` | `echosense/detections` | MQTT topic |
| `COAP_HOST` | `0.0.0.0` | CoAP server bind host |
| `COAP_PORT` | `5683` | CoAP server port |
| `EDGE_LAT` | `0.0` | Edge node latitude (simulator) |
| `EDGE_LNG` | `0.0` | Edge node longitude (simulator) |
| `LOW_BANDWIDTH` | `0` | `1` to use binary LoRa protocol |

Database is stored at `data/echosense.db` (SQLite, WAL mode).  
Audio clips are saved to `data/clips/<device_id>/`.

---

## 🛠 Advanced Usage

### Run components manually (Windows)
```powershell
# 1. Activate venv
.\venv\Scripts\Activate.ps1

# 2. Start server
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

# 3. Start recorder (separate window)
python edge\laptop_b_sender.py --server-url http://127.0.0.1:8000
```

### Run components manually (Linux / macOS)
```bash
source venv/bin/activate

# Server
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Recorder (separate terminal)
python edge/laptop_b_sender.py --server-url http://127.0.0.1:8000
```

### MQTT ingestion
```bash
python edge/simulator.py --demo --mqtt --mqtt-broker localhost --mqtt-port 1883
```

### CoAP ingestion
```bash
python edge/simulator.py --demo --coap --coap-host localhost --coap-port 5683
```

### Export data
```bash
# CSV
curl "http://127.0.0.1:8000/api/export?format=csv" -o detections.csv

# GeoJSON
curl "http://127.0.0.1:8000/api/export?format=geojson" -o detections.geojson
```

---

## 📦 Python Dependencies

Core (installed via `requirements.txt`):
```
fastapi, uvicorn, sqlalchemy, pydantic
requests, numpy, pandas, scipy
python-multipart, sounddevice, librosa
```

Optional (installed by launcher scripts):
```
birdnetlib      # BirdNET AI inference
webrtcvad       # Voice Activity Detection
paho-mqtt       # MQTT support
aiocoap         # CoAP support
```

---

> [!NOTE]
> Check `docs/` for architecture diagrams and technical specifications.

> [!IMPORTANT]
> BirdNET (`birdnetlib`) downloads a ~100 MB model on first run. Ensure internet access during the first launch.
