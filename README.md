# EchoSense
### Comparison Table

| Dimension | Legacy Manual Surveys | EchoSense Infrastructure |
|---|---|---|
| Persistence | paper/field notes, delayed entry | local SQLite buffer + durable SQL database |
| Data Latency | days/weeks | seconds/minutes end-to-end |
| Error Rate | high operator variance | deterministic preprocessing + validation |
| Operational Cost | high personnel/time | upfront hardware + low per-sample cost |

## Installation

**Backend setup**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```
---
### Scalability

EchoSense is designed for horizontal scaling. Each edge node is stateless with respect to the central datastore; it maintains local buffer state (SQLite/CSV) only for transient disconnection handling. The ingestion API is scale-out capable behind a standard load balancer. Local buffer store-and-forward provides 99.9% data reliability by persisting input until acknowledgement from backend, replaying on recovery, and applying idempotent API semantics in the backend.

---

### The Team

Team Dugtrio + 1

---
[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/AcmwgnIU)
