# NIDS Backend: Production-Ready AI Engine

This is the core intelligence layer of the Network Intrusion Detection System (NIDS), rewritten to support multi-model, multi-dataset, and real-time network flow analysis.

## 🚀 Key Features

*   **Unified Feature Schema**: Standardized flow metrics (duration, packet counts, byte counts, ports, protocol).
*   **Multi-Dataset Support**: Built-in mapping for:
    *   **CIC-IDS 2017** (Primary)
    *   **UNSW-NB15** (Secondary)
    *   **NSL-KDD** (Legacy/Simplified)
*   **Dual-Model Detection**:
    *   **RandomForestClassifier**: Multi-class attack categorization.
    *   **IsolationForest**: Statistical anomaly detection on normal traffic baselines.
*   **Real-time Sniffing (Scapy)**: Group individual packets into flows on selectable interfaces.
*   **Hybrid Alert Storage**: In-memory `deque` for live dashboard updates + **SQLite** persistence for historical forensics.
*   **Explainable AI**: SHAP-based feature importance for every flagged alert.

---

## 🛠️ Usage

### Training the Models

Place your dataset (CSV) in `/backend/data/` and run the training script:

```bash
python train.py
```

The script will:
1.  Auto-detect the dataset type (CIC-IDS, UNSW, or NSL-KDD).
2.  Preprocess and Clean using the `DataCleaner`.
3.  Train both classification and anomaly models.
4.  Export artifacts to `models/` and `data/output/`.

### Real-Time Capture

1.  **List Interfaces**: `GET /api/interfaces`
2.  **Start Sniffing**: `POST /api/start-capture?interface=eth0`
3.  **Monitor Stats**: `GET /api/stats`
4.  **View Alerts**: `GET /api/alerts` (Real-time) or `GET /api/history` (Persistence)

### Bulk CSV Analysis

Upload any network capture CSV to `POST /api/analyze-csv` to generate a summary threat report.

---

## 🐳 Docker Deployment

The backend is fully containerized. To run with real-time sniffing capabilities:

```bash
# Note: Real-time capture requires host networking in most environments
docker build -t nids-backend ./backend
docker run -p 8000:8000 --network host nids-backend
```

---

## 🧠 Standards & Schema

The AI Engine uses 6 standard features:

| Feature | Description |
|---|---|
| `duration` | Total duration of the flow in milliseconds |
| `packet_count` | Total packets (Forward + Backward) |
| `byte_count` | Total bytes exchanged (Forward + Backward) |
| `src_port` | Source Port |
| `dst_port` | Destination Port |
| `protocol` | IP Protocol Number (6=TCP, 17=UDP, 1=ICMP) |
