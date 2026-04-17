# EchoSense - Audio Processing Specifications

This document specifies the audio processing pipeline and server-side classification architecture for EchoSense.

---

## Voice Activity Detection (VAD)

A field environment produces continuous audio: wind, rain, rustling leaves. Running classification on every frame wastes compute and produces noisy detections. VAD filters out frames that cannot contain biological signals.

### Required Implementation

- **Compute RMS energy and zero-crossing rate** for each frame
- **Discard frames** where RMS is below `vad_threshold_db` AND zero-crossing rate is in the range typical of wind noise (configurable)
- **Apply hold-on / hold-off logic**: once a sound event is detected, continue capturing for `hold_on_sec` seconds even if energy drops momentarily (prevents cutting off the tail of a birdcall)
- **Log percentage discarded** by VAD per capture window (useful for tuning threshold in noisy environments)

### Current Status
- Custom VAD implementation in `edge/vad.py` with RMS dB and zero-crossing rate
- Simulator uses `webrtcvad` library
- Hold-on logic implemented in `filter_audio()`
- **Configurable wind noise ZCR range** - Implemented via `VAD_ZCR_MIN` and `VAD_ZCR_MAX` environment variables
- **Percentage discarded logging** - Implemented in `filter_audio()` which returns `(segments, percentage_discarded)`
- **Pre-emphasis filter** - Implemented as `pre_emphasis()` function in `edge/vad.py`

---

## Mel Spectrogram Extraction

### Required Specifications

- **Pre-emphasis filter**: `y[n] = x[n] - 0.97 × x[n-1]` to boost high-frequency content
- **Hamming window**: Apply to each frame before FFT
- **Mel-scaled filterbank energies**: 64 mel bins, 25 ms frame length, 10 ms hop length
- **Log compression**: `log(mel_energy + 1e-6)`
- **Normalization**: Subtract mean and divide by standard deviation computed on the training dataset
- **Output shape**: (128, 300) time steps × mel bins for 3-second clip (adjust for sample rate and hop length)

This 2D representation is fed directly into the classification CNN and treated as a greyscale image.

### Current Status
Not implemented in codebase.

### Implementation Options
- Use `librosa` library for Python simulator
- Custom implementation for ESP32 (complex)
- Server-side endpoint for debugging/visualization

---

## MFCC Enhancement (For ESP32)

MFCC extraction is already implemented in `edge/mfcc_lite.h` with pre-emphasis, framing, hamming window, FFT, mel filterbank, log compression, and DCT.

### Current Status
- **Delta and delta-delta coefficients** - Implemented as `compute_delta()` and `compute_delta_delta()` functions in `edge/mfcc_lite.h`

---

## Server-Side Classification Architecture

For server-side classification, use a pre-trained CNN fine-tuned on bioacoustic data.

### Model Architecture

```
Input: (1, 128, 300) mel spectrogram (batch=1, channels=1, freq=128, time=300)
    │
    ▼
EfficientNet-B0 (pretrained ImageNet backbone, adapted for single-channel input)
    OR
BirdNET-Analyzer (Cornell Lab's open-source bird sound classifier — ONNX available)
    │
    ▼
Global Average Pooling
    │
    ▼
Dense(256, ReLU) → Dropout(0.3) → Dense(N_species, Softmax)
    │
    ▼
Output: probability distribution over N species + background class
```

### Recommended Pre-trained Models

| Model | Species Coverage | Format | Size | Inference Speed (CPU) |
|-------|------------------|--------|------|------------------------|
| BirdNET-Analyzer v2.4 | 6,522 bird species | TFLite + ONNX | 50 MB | ~0.3 sec/clip |
| BirdNET-Lite | 984 bird species | TFLite | 11 MB | ~0.1 sec/clip |
| Perch (Google) | 10,000+ bird species | TF SavedModel | 120 MB | ~0.5 sec/clip |
| Custom EfficientNet | User-defined | ONNX | 20–50 MB | ~0.2 sec/clip |

**Note:** You are not expected to train a model from scratch. Use BirdNET-Analyzer or another pre-trained model for bird classification. The engineering challenge is the system architecture (ingestion, transmission, storage, pattern analysis, visualization) not model training. Fine-tuning on a custom dataset is a bonus.

### Post-Processing

- **Confidence thresholding**: Only emit detections where confidence ≥ threshold (default 0.65 for common species; consider 0.80 for rare/protected species to reduce false alerts)
- **Temporal deduplication**: If the same species is detected in three consecutive 3-second windows, emit one detection record, not three. Use a sliding window suppressor with configurable duration
- **Multi-label detection**: A single audio window may contain multiple overlapping species calls. Emit a detection for each species exceeding the threshold
- **Unknown sounds**: For unknown sounds above a certain energy threshold, emit `{ species: "unknown", confidence: null }` so unusual sounds are not silently discarded

---

## Edge Inference (For Capable Devices)

For devices capable of running inference locally (Raspberry Pi 4, Jetson Nano, or STM32-class MCU with CMSIS-NN):

### Required Implementation

- **Export classification model** to TensorFlow Lite (.tflite) or ONNX Runtime (.onnx)
- **Apply post-training quantisation (INT8)** to reduce model size and inference latency by 2–4×
- **Benchmark inference time** per 3-second clip on target hardware and report in README
- **Site-specific models**: Edge model need not cover all species - a site-specific model covering 20–50 most likely species at deployment site is sufficient and dramatically reduces model size

### Edge vs Server Classification Tradeoff

| Aspect | Edge Inference | Server Inference |
|--------|----------------|------------------|
| Latency | Immediate | Network-dependent |
| Bandwidth | Send detections only (< 100 bytes/event) | Send audio clips (50–200 KB/clip) |
| Power | Higher during inference burst | Lower (offload to server) |
| Privacy | Audio never leaves device | Audio clips stored on server |
| Accuracy | Quantised model (~5% accuracy drop) | Full-precision model |
| Connectivity | Works offline | Requires connection |

### Configuration
EchoSense must support both modes. The device config `edge_inference: true/false` switches between them.

### Recently Completed
- **edge_inference config switch** - Implemented as `--edge-inference` command-line flag in edge/simulator.py

---

## Transmission Layer

### Current Status
- **Binary format (22 bytes)**: Implemented in `backend/logic/binary_parser.py` and `edge/simulator.py`
- **Offline buffering**: Implemented in `edge/buffer.py` with CSV storage, batch flushing, and pruning
- **HTTP/JSON**: Implemented for WiFi transmission

### Missing Features

**Transmission Modes:**
- **MQTT support** - For LoRaWAN, NB-IoT, WiFi, and cellular deployments
- **CoAP support** - For NB-IoT constrained devices
- **LoRaWAN integration** - For TTN gateway connectivity
- **Unified endpoint** - Backend must accept all modes (MQTT, CoAP, HTTP) through unified topic/endpoint

### Required Transmission Mode Support

| Mode | Protocol | Bandwidth | Max Range | Power | Status |
|------|----------|-----------|-----------|-------|--------|
| LoRa | Raw LoRa + MeshWave (PS3) | ~250 bps | 2–15 km | Very low | Binary format implemented |
| LoRaWAN | LoRaWAN + TTN gateway | ~250 bps | 2–15 km | Very low | **NOT IMPLEMENTED** |
| NB-IoT | CoAP / MQTT over NB-IoT | ~50 kbps | National | Low | **NOT IMPLEMENTED** |
| WiFi | MQTT / HTTP POST | High | ~100 m | Medium | HTTP implemented, **MQTT NOT** |
| Cellular | MQTT / HTTP | High | National | High | HTTP implemented, **MQTT NOT** |

---

## API Endpoints

### Current Status
- **POST /api/detections** - Implemented (JSON batch ingest)
- **POST /api/detections/binary** - Implemented (22-byte LoRa binary ingest)
- **GET /api/detections** - Implemented (query by device, species, date range)
- **POST /api/devices** - Implemented (register new device)
- **GET /api/devices** - Implemented (list all devices with status)
- **PATCH /api/devices/:id/telemetry** - Implemented (update battery/temp)
- **GET /api/species** - Implemented (list species with counts)
- **GET /api/species/:name/timeline** - Implemented (detection frequency time series)
- **GET /api/sites/:id/diversity** - Implemented (diversity index time series)
- **GET /api/export** - Implemented (CSV, GeoJSON export)

**Validation & Deduplication** - All implemented:
- Confidence threshold (0.3) via Pydantic @field_validator
- GPS coordinate validation (±0.1° tolerance) in detections.py
- Deduplication by (device_id, timestamp, species) - idempotent ingest
- Rate limiting (1000 records/hour) with threading.Lock

### Missing Endpoints

- None (all specified endpoints implemented)

### Recently Completed
- **GET /api/devices/:id/health** - Implemented (returns telemetry history from detection records)
- **POST /api/clips** - Implemented (placeholder endpoint for audio clip upload)

---

## Analytics

### Current Status
- **Daily Activity Curve** - Implemented (`/api/analytics/activity-curve`): hourly detection counts, mean per hour, peak hour
- **Phenology Tracking** - Implemented (`/api/analytics/phenology`): first/last seen, peak 14-day window, season length, monthly heatmap
- **Species Richness & Diversity** - Implemented (`/api/analytics/diversity`): species richness, Shannon diversity index, Simpson diversity index, top 5 species (30-day rolling)
- **Site Diversity Timeline** - Implemented (`/api/sites/{site_id}/diversity`): rolling 7-day Shannon index and species richness
- **Species Timeline** - Implemented (`/api/species/{name}/timeline`): daily detection counts per species

### Missing Features

**Detection Density Time Series:**
- **Materialized aggregates** - Currently computed on-demand; need pre-computed hourly/daily/weekly/monthly aggregates stored in database
- **Background refresh job** - Periodic job to refresh aggregates (not implemented)
- **Multiple resolutions support** - Hourly (7 days), Daily (90 days), Weekly (2 years), Monthly (full history)

### Recently Completed
- **Simpson's diversity index** - Implemented in `/api/analytics/diversity` endpoint
- **Multi-year phenology heatmap** - Implemented as `yearly_heatmap` in phenology endpoint (year × day-of-year)
- **Multi-year trend tracking** - Implemented as `yearly_trends` in phenology endpoint (first/last detection per year)
