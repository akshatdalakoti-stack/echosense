# EchoSense System Diagrams

---

## 1. High-Level Architecture Diagram

This shows all major system **components** and how they communicate at a functional level.

```mermaid
graph TB
    subgraph HARDWARE["🔌 Hardware Layer"]
        ESP32["ESP32 / IoT Node<br/>(Microphone + MCU)"]
        MESH["Mesh Relay Node<br/>(LoRa / ESP-NOW)"]
    end

    subgraph EDGE["💻 Edge Layer (PC/RPi)"]
        SIM["Edge Simulator<br/>(simulator.py)"]
        VAD["Voice Activity Detection<br/>(webrtcvad / vad.py)"]
        BNET["BirdNET Inference<br/>(birdnetlib)"]
        BUF["Local Buffer<br/>(buffer.py — CSV offline store)"]
        MFCC["MFCC-Lite<br/>(mfcc_lite.h — on-device feature extraction)"]
    end

    subgraph TRANSPORT["📡 Transport Layer"]
        HTTP["HTTP REST<br/>:8000"]
        MQTT["MQTT Broker<br/>:1883"]
        COAP["CoAP Server<br/>:5683"]
        LORA["LoRa / Binary<br/>22-byte packet"]
    end

    subgraph BACKEND["🖥️ Backend (FastAPI)"]
        API["FastAPI App<br/>(main.py)"]
        subgraph ROUTES["Routes"]
            R_DET["detections.py"]
            R_DEV["devices.py"]
            R_AN["analytics.py"]
            R_TRANS["transmission.py"]
            R_MESH["mesh.py"]
            R_PROC["processing.py"]
        end
        subgraph LOGIC["Logic"]
            PARSER["binary_parser.py<br/>(22-byte LoRa decode)"]
            AGG["aggregates.py<br/>(hourly/daily/weekly/monthly)"]
            MQTT_SUB["mqtt_subscriber.py"]
            COAP_SRV["coap_server.py"]
        end
        DB["SQLite Database<br/>(echosense.db)"]
    end

    subgraph FRONTEND["🌐 Frontend (React + Vite)"]
        DASH["Dashboard<br/>:8000/dashboard/"]
        MAP["Map View<br/>(Leaflet.js)"]
        CARDS["Device Detail Cards"]
        ANALYTICS["Diversity Analytics<br/>(Charts)"]
    end

    %% Hardware → Transport
    ESP32 -->|"HTTP POST /api/clips<br/>(raw .wav)"| HTTP
    ESP32 -->|"HTTP POST /api/ingest/binary<br/>(22-byte LoRa packet)"| HTTP
    ESP32 -->|"MQTT publish"| MQTT
    ESP32 -->|"CoAP POST"| COAP
    MESH -->|"LoRa relay → HTTP"| HTTP

    %% Edge → Transport
    SIM -->|"HTTP POST /api/detections<br/>(JSON)"| HTTP
    SIM -->|"HTTP POST /api/ingest/binary<br/>(binary)"| HTTP
    VAD --> BNET
    BNET --> SIM
    SIM -.->|"offline fallback"| BUF
    BUF -.->|"flush on reconnect"| HTTP

    %% ESP32 on-device
    MFCC -.->|"on-device feature extraction"| ESP32

    %% Transport → Backend
    HTTP --> API
    MQTT --> MQTT_SUB --> API
    COAP --> COAP_SRV --> API

    %% Backend internal
    API --> ROUTES
    R_DET --> PARSER
    R_DET --> DB
    R_TRANS --> DB
    R_DEV --> DB
    R_AN --> AGG
    AGG --> DB
    R_MESH --> DB

    %% Backend → Frontend
    DB -->|"REST API queries"| DASH
    DASH --> MAP
    DASH --> CARDS
    DASH --> ANALYTICS
```

---

## 2. Low-Level Data Flow Diagram

This shows how the **actual data bytes** transform from audio captured on the ESP32 all the way into the dashboard.

```mermaid
flowchart TD
    A["🎙️ Microphone captures audio\n(raw PCM samples)"]

    subgraph ESP32_PATH["ESP32 Path (On-Device)"]
        B1["MFCC-Lite feature extraction\n(mfcc_lite.h)\nInput: PCM samples\nOutput: 40-band MFCC array"]
        B2["Pack into 22-byte LoRa binary packet\n──────────────────────────────\n4s  device_id  (e.g. 'E-NK')\n4B  unix timestamp\n2B  species_idx  (0–19)\n1B  confidence   (0–100 int)\n4f  latitude     (IEEE float)\n4f  longitude    (IEEE float)\n1B  battery_pct\n1b  temp_c\n1x  padding\n──────────────────────────────\nTotal: 22 bytes"]
        B3["POST /api/ingest/binary\nContent-Type: application/octet-stream"]
    end

    subgraph EDGE_PATH["Edge / PC Path (BirdNET Mode)"]
        C1["Drop .wav file into\nedge/recordings/"]
        C2["VAD check\n(webrtcvad)\nPass if ≥ 10% voiced frames\nSkip silent audio"]
        C3["BirdNET Inference\n(birdnetlib)\nReturns list of:\n{ species, common_name,\n  confidence, start_time, end_time }"]
        C4["Confidence threshold filter\n(default ≥ 0.65)\nDiscard low-confidence detections"]
        C5["Build JSON payload:\n{ device_id, timestamp, species,\n  confidence, lat, lng,\n  battery_pct, temp_c }"]
        C6["POST /api/detections\nContent-Type: application/json\nBody: List[DetectionCreate]"]
    end

    subgraph BACKEND["FastAPI Backend"]
        D1["Receive binary blob\n(22 bytes)"]
        D2["binary_parser.parse_binary_payload()\n↓\nUnpack struct: >4s I H B f f B b x\nLookup species_idx → scientific name\nConvert conf_int / 100 → float\nConvert unix_ts → datetime UTC"]
        D3["Receive JSON list\nPydantic validation:\n• confidence ≥ 0.05\n• species != 'Unknown'\n• Rate limit: ≤ 1000/hr per device\n• GPS bounds: ≤ 0.1° from registered loc"]
        D4["Deduplication check\nSELECT WHERE device_id + timestamp + species\nSkip if already exists"]
        D5["INSERT INTO detections\n(id, device_id, species, confidence,\ntimestamp, latitude, longitude,\nbattery_pct, temp_c, hop_count)"]
        D6["Aggregate refresh\naggregates.py\n↓\nUpsert into:\n• detections_hourly\n• detections_daily\n• detections_weekly\n• detections_monthly"]
        D7["Upsert Device record\ndevices table:\n• Auto-register on first binary contact\n• Update last_seen + battery_pct on each packet"]
    end

    subgraph DASHBOARD["React Dashboard"]
        E1["GET /api/detections?limit=100\nPolls every 30s\nReturns: List[DetectionOut]"]
        E2["GET /api/devices\nReturns node locations + battery status"]
        E3["GET /api/analytics/timeline\nGET /api/analytics/diversity\nGET /api/analytics/species-timeline"]
        E4["Map View\nLeaflet.js markers at lat/lng\nColour = species category"]
        E5["Detail Cards\nSpecies name | Common name\nConfidence bar\nTimestamp + device ID"]
        E6["Analytics Charts\nDiversity index over time\nSpecies detection heatmap\nHourly/daily/weekly views"]
    end

    A --> ESP32_PATH
    B1 --> B2 --> B3
    A --> C1
    C1 --> C2 --> C3 --> C4 --> C5 --> C6

    B3 --> D1 --> D2 --> D4
    C6 --> D3 --> D4
    D4 --> D5 --> D6
    D4 --> D7

    D5 --> E1 --> E4
    D5 --> E1 --> E5
    D7 --> E2 --> E4
    D6 --> E3 --> E6
```

---

## Key Data Contracts Summary

### Binary Packet Format (ESP32 → `/api/ingest/binary`)
| Offset | Size | Type | Field |
|--------|------|------|-------|
| 0 | 4B | `4s` | `device_id` (ASCII, zero-padded) |
| 4 | 4B | `I` | `unix_timestamp` (UTC) |
| 8 | 2B | `H` | `species_idx` (0–19 lookup table) |
| 10 | 1B | `B` | `confidence` (0–100 integer) |
| 11 | 4B | `f` | `latitude` (IEEE 754 float) |
| 15 | 4B | `f` | `longitude` (IEEE 754 float) |
| 19 | 1B | `B` | `battery_pct` (0–100) |
| 20 | 1B | `b` | `temp_c` (signed integer °C) |
| 21 | 1B | `x` | padding |
| **Total** | **22B** | | |

### JSON Detection Payload (Edge → `/api/detections`)
```json
[{
  "device_id": "E-NK",
  "timestamp": "2026-04-19T05:00:00Z",
  "species": "Himalayan Bulbul | Pycnonotus leucogenys",
  "confidence": 0.8712,
  "latitude": 29.3919,
  "longitude": 79.4542,
  "battery_pct": 87,
  "temp_c": 22
}]
```

### Database Tables
| Table | Purpose |
|-------|---------|
| `detections` | Raw detection events (one row per species per timestamp) |
| `devices` | IoT node registry with GPS + heartbeat |
| `mesh_topology` | Node-to-node LoRa links with RSSI + hop count |
| `detections_hourly` | Pre-aggregated counts per hour |
| `detections_daily` | Pre-aggregated counts per day |
| `detections_weekly` | Pre-aggregated counts per week |
| `detections_monthly` | Pre-aggregated counts per month |
