# 🛡️ AI-Powered Network Intrusion Detection System (NIDS)

![Banner](https://img.shields.io/badge/Status-Production--Ready-success?style=for-the-badge&logo=securityscorecard)
![Tech](https://img.shields.io/badge/Stack-React%20%7C%20FastAPI%20%7C%20Scikit--Learn-blue?style=for-the-badge&logo=react)
![XAI](https://img.shields.io/badge/AI-Explainable%20(XAI)-orange?style=for-the-badge&logo=pytorch)

A state-of-the-art Network Intrusion Detection System that merges high-accuracy **Machine Learning** with **Explainable AI (XAI)**. It provides security administrators with real-time visibility into network threats, complete with automated reasoning and mitigation suggestions.

## 🌟 Premium Features

### 🔍 Real-Time Intelligent Sniffing
- **Vectorized Analysis**: High-throughput packet processing engine using Scapy and NumPy.
- **Protocol Agnostic**: Analyzes TCP, UDP, and ICMP traffic with deep feature extraction.
- **Hardware-Optimized**: Automatic mapping to physical network adapters (WiFi/Ethernet) on Windows and Linux.

### 🧠 Dual-Engine AI Core
- **The Classifier**: A `RandomForest` model trained on 2M+ flows for identifying known attack patterns (DDoS, Probe, PortScan, etc.).
- **The Guardian**: An `IsolationForest` unsupervised model for detecting zero-day anomalies that don't match known signatures.
- **Global Feature Schema**: Standardized 6-feature pipeline (duration, counts, bytes, ports, protocols) for cross-dataset compatibility.

### 📊 Explainable Security Dashboard
- **SHAP Integration**: Visualizes exactly *why* a flow was flagged, highlighting the most suspicious features.
- **Activity Heatmaps**: Continuous D3.js-powered traffic monitoring.
- **Live Notifications**: Instant alerts in the unified security feed for critical threats.

## 🏗️ Project Structure

```text
📂 Network Traffic Analyzer
├── 📂 backend           # FastAPI + ML Engine
│   ├── 📂 app           # API Routing & Schemas
│   ├── 📂 data          # SQL Databases & ML Artifacts
│   ├── 📂 models        # Trained .pkl Model Files
│   ├── 📂 services      # Core logic (Capture, Model, Alerts)
│   ├── 📂 utils         # Standardized Data Cleaning & AI Schemas
│   └── 📂 tests         # Security & Unit Tests
├── 📂 frontend          # React + Vite Dashboard
│   ├── 📂 src/components # Reusable UI Modules
│   ├── 📂 src/pages      # Dashboard Views
│   └── 📂 src/services   # API Connectivity Layer
├── 📂 docker            # Deployment configurations
└── 📄 Makefile          # Unified project management
```

## 🚀 Quick Start Guide

### 1. Project Installation
Use the provided `Makefile` to set up both environments automatically:
```bash
make install
```

### 2. Configure Environment
Create your `.env` file from the provided example:
```bash
cp .env.example .env
# Set VITE_API_URL=http://localhost:8000
```

### 3. Start the Engines
In two separate terminals, launch the backend and frontend:

**Backend:**
```bash
make dev-backend
```

**Frontend:**
```bash
make dev-frontend
```

## 🛠️ Deployment (Docker)
For production-ready deployment with a single command:
```bash
make up
```

## 📝 Training Custom Models
If you have custom PCAP datasets, place them in `backend/data/raw/` and run:
```bash
make train
```

---

> [!IMPORTANT]
> **Windows Users**: Ensure you have **Npcap** or **WinPcap** installed for the real-time sniffer to access network hardware. Download it at [npcap.com](https://npcap.com/).

© 2026 NIDS Team | Optimized for SOC Level 2/3 Environments
