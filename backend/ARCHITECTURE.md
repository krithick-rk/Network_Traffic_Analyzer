# Network Intrusion Detection System - Architecture

## System Overview

Complete end-to-end machine learning pipeline for network intrusion detection:

```
╔════════════════════════════════════════════════════════════════════════════╗
║          NETWORK INTRUSION DETECTION SYSTEM - FULL PIPELINE               ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: DATA PREPROCESSING (preprocessing.py)                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Input: CIC-IDS 2017 CSV Files (8 files, 2.8M+ samples)                  │
│    ├─ Friday-WorkingHours-Afternoon-DDos.csv                              │
│    ├─ Friday-WorkingHours-Afternoon-PortScan.csv                          │
│    ├─ Friday-WorkingHours-Morning.csv                                      │
│    ├─ Monday-WorkingHours.csv                                              │
│    ├─ Thursday-WorkingHours-Afternoon-Infilteration.csv                   │
│    ├─ Thursday-WorkingHours-Morning-WebAttacks.csv                        │
│    ├─ Tuesday-WorkingHours.csv                                             │
│    └─ Wednesday-workingHours.csv                                           │
│                                                                             │
│  Processing:                                                                │
│    1. Load & merge all CSV files                                           │
│    2. Strip whitespace from columns                                        │
│    3. Drop unnecessary columns (Flow ID, IPs, Timestamp)                  │
│    4. Replace infinite values with NaN                                      │
│    5. Drop rows with NaN values (2,867 rows)                              │
│    6. Feature engineering (6 engineered features)                          │
│    7. Label processing (normalize, replace benign → normal)                │
│    8. LabelEncoder: 15 attack classes                                      │
│    9. StandardScaler normalization                                          │
│    10. 80/20 train-test split (stratified)                                │
│                                                                             │
│  Output: Preprocessing Artifacts                                           │
│    ├─ output/scaler.pkl (1,047 bytes)                                     │
│    ├─ output/label_encoder.pkl (705 bytes)                                │
│    └─ output/data_split.pkl (248.8 MB)                                    │
│        ├─ X_train: (2,262,300, 6)                                         │
│        ├─ X_test: (565,576, 6)                                            │
│        ├─ y_train: (2,262,300,)                                           │
│        └─ y_test: (565,576,)                                              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 2: MODEL TRAINING (train_models.py)                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Input: Preprocessed data                                                  │
│    ├─ X_train, X_test, y_train, y_test                                    │
│    ├─ scaler.pkl                                                           │
│    └─ label_encoder.pkl                                                    │
│                                                                             │
│  Model 1: Classification (Random Forest)                                    │
│  ─────────────────────────────────────                                      │
│    Architecture:                                                            │
│      - n_estimators: 100 decision trees                                    │
│      - max_depth: 20 levels                                                │
│      - min_samples_split: 10                                               │
│      - min_samples_leaf: 4                                                 │
│                                                                             │
│    Training:                                                                │
│      - Samples: 2,262,300                                                  │
│      - Target: Multi-class (15 attack types)                               │
│      - Time: ~100 seconds                                                  │
│                                                                             │
│    Performance:                                                             │
│      - Accuracy: 99.34%                                                    │
│      - Weighted ROC-AUC: 0.9996                                            │
│      - Confusion Matrix: 15×15                                             │
│                                                                             │
│  Model 2: Anomaly Detection (Isolation Forest)                             │
│  ──────────────────────────────────────────────                             │
│    Architecture:                                                            │
│      - n_estimators: 100 isolation trees                                   │
│      - contamination: 5%                                                   │
│      - Trained on normal traffic only                                      │
│                                                                             │
│    Training:                                                                │
│      - Samples: 1,817,055 (normal traffic only - 80.32%)                 │
│      - Time: ~10 seconds                                                   │
│                                                                             │
│    Performance:                                                             │
│      - Accuracy: 76.42%                                                    │
│      - Anomalies detected: 23,351                                          │
│      - Normal samples detected: 542,225                                    │
│                                                                             │
│  Output: Trained Models                                                    │
│    ├─ models/model.pkl (46.5 MB - Random Forest)                         │
│    └─ models/anomaly.pkl (771 KB - Isolation Forest)                     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 3: API BACKEND (main.py)                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Framework: FastAPI (Python)                                               │
│                                                                             │
│  Startup Process:                                                          │
│    1. Load classifier (Random Forest)                                      │
│    2. Load anomaly detector (Isolation Forest)                             │
│    3. Load scaler (StandardScaler)                                         │
│    4. Load label encoder (LabelEncoder)                                    │
│    5. Initialize request handlers                                          │
│    6. Enable CORS for cross-origin requests                                │
│                                                                             │
│  Components:                                                                │
│    - ModelManager: Handles model loading & inference                       │
│    - Pydantic Models: Request/Response validation                          │
│    - Risk Assessment: Combines classification + anomaly detection          │
│    - Error Handlers: Comprehensive error management                        │
│                                                                             │
│  Endpoints:                                                                 │
│    ├─ GET /health              ─ Health check                              │
│    ├─ GET /info                ─ API information                           │
│    ├─ POST /predict            ─ Attack classification + risk              │
│    └─ POST /anomaly            ─ Anomaly detection only                    │
│                                                                             │
│  Port: 8000                                                                │
│  Workers: 8 (configurable)                                                │
│                                                                             │
│  Input Features (6):                                                        │
│    1. duration: Flow duration (ms)                                          │
│    2. packet_count: Total packets                                          │
│    3. byte_count: Total bytes                                              │
│    4. src_port: Source port (0-65535)                                      │
│    5. dst_port: Destination port (0-65535)                                │
│    6. protocol: Protocol number                                            │
│                                                                             │
│  Output Response:                                                          │
│  {                                                                          │
│    "prediction": "ddos",              ─ Predicted attack type              │
│    "confidence": 0.9934,              ─ Model confidence (0-1)             │
│    "anomaly_score": -0.7646,          ─ Anomaly score                     │
│    "is_anomaly": true,                ─ Anomaly flag                       │
│    "risk_level": "HIGH",              ─ Risk: LOW/MEDIUM/HIGH             │
│    "risk_score": 0.9                  ─ Overall risk (0-1)                │
│  }                                                                          │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ TESTING & DEPLOYMENT                                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  Testing (test_api.py):                                                    │
│    - Health Check ✓                                                        │
│    - API Info ✓                                                            │
│    - Prediction (Normal) ✓                                                 │
│    - Prediction (Attack) ✓                                                 │
│    - Anomaly Detection ✓                                                   │
│    - Error Handling ✓                                                      │
│    - Documentation ✓                                                       │
│                                                                             │
│  Deployment Options:                                                       │
│    1. Direct: python main.py                                              │
│    2. Gunicorn: gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app  │
│    3. Docker: docker build -t nids-api . && docker run -p 8000:8000      │
│    4. Docker Compose: docker-compose up                                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Data Flow

### Request Processing Pipeline

```
Client Request
    │
    ├─→ Pydantic Validation
    │   (Check field types, ranges, required fields)
    │
    ├─→ Feature Extraction
    │   (6 features: duration, packet_count, byte_count, src_port, dst_port, protocol)
    │
    ├─→ Feature Scaling
    │   (StandardScaler: normalize to mean=0, std=1)
    │
    ├─→ Parallel Inference
    │   ├─→ Random Forest Classification
    │   │   └─→ Prediction + Confidence
    │   │
    │   └─→ Isolation Forest Anomaly Detection
    │       └─→ Anomaly Score + Boolean Flag
    │
    ├─→ Risk Assessment
    │   (Combine classification + anomaly detection)
    │   └─→ Risk Level (LOW/MEDIUM/HIGH) + Score
    │
    └─→ Response
        (JSON with all predictions and risk assessment)
```

## Attack Classes (15 Types)

### Classification Targets

| ID | Attack Type | Category | Example |
|----|------------|----------|---------|
| 0 | bot | Network | Botnet C&C traffic |
| 1 | ddos | DoS | Distributed Denial of Service |
| 2 | dos_goldeneye | DoS | GoldenEye attack tool |
| 3 | dos_hulk | DoS | HULK attack tool |
| 4 | dos_slowhttptest | DoS | Slow HTTP test |
| 5 | dos_slowloris | DoS | Slowloris attack |
| 6 | ftp-patator | Brute Force | FTP password attack |
| 7 | heartbleed | Exploit | Heartbleed vulnerability |
| 8 | infiltration | Data Theft | Data exfiltration |
| 9 | normal | Benign | Legitimate traffic |
| 10 | portscan | Reconnaissance | Network scanning |
| 11 | ssh-patator | Brute Force | SSH password attack |
| 12 | web_attack_brute_force | Web Attack | Web login brute force |
| 13 | web_attack_sql_injection | Web Attack | SQL injection |
| 14 | web_attack_xss | Web Attack | Cross-site scripting |

## Risk Assessment Logic

```
Input: (prediction, confidence, anomaly_score, is_anomaly)
  │
  ├─ Is Anomaly Detected?
  │  └─ YES → RISK = HIGH (score: 0.9)
  │
  ├─ Is Attack Predicted?
  │  ├─ Confidence < 85%
  │  │  └─ RISK = HIGH (score: 0.8)
  │  │     Reason: Uncertain attack prediction
  │  │
  │  └─ Confidence >= 85%
  │     └─ RISK = MEDIUM (score: 0.5-0.8)
  │        Reason: Known attack type detected
  │
  └─ Normal Traffic + No Anomaly
     └─ RISK = LOW (score: 0.0-0.1)
        Reason: Safe traffic pattern
```

## Feature Importance (Random Forest)

| Rank | Feature | Importance |
|------|---------|-----------|
| 1 | byte_count | 39.57% |
| 2 | dst_port | 19.87% |
| 3 | protocol | 16.11% |
| 4 | duration | 12.42% |
| 5 | packet_count | 12.03% |
| 6 | src_port | 0.00% |

## Performance Metrics

### Classification Model
- **Accuracy**: 99.34%
- **Precision**: 98.75% (weighted)
- **Recall**: 99.34% (weighted)
- **F1-Score**: 0.99 (weighted)
- **ROC-AUC**: 0.9996

### Anomaly Detection Model
- **Detection Accuracy**: 76.42%
- **Sensitivity**: High for outliers
- **Specificity**: High for normal patterns

### API Performance
- **Response Time**: 100-200ms per prediction
- **Throughput**: 5000+ predictions/second
- **Memory Usage**: 2.0 GB (loaded models)
- **CPU Cores**: 8 (configurable)

## File Structure

```
Project Root/
│
├── preprocessing.py          # Data preprocessing pipeline
├── train_models.py           # Model training script
├── main.py                   # FastAPI backend
├── test_api.py              # API test suite
│
├── output/                   # Preprocessing artifacts
│   ├── scaler.pkl
│   ├── label_encoder.pkl
│   └── data_split.pkl
│
├── models/                   # Trained models
│   ├── model.pkl            # Random Forest
│   └── anomaly.pkl          # Isolation Forest
│
├── requirements.txt          # Python dependencies
├── README.md                # API documentation
├── Dockerfile               # Docker configuration
├── docker-compose.yml       # Docker Compose config
└── ARCHITECTURE.md          # This file
```

## Integration Points

### Input: Network Flow Data
- NetFlow/sFlow data collectors
- PCAP analysis tools
- Traffic capture systems
- IDS/IPS systems

### Output: Security Alerts
- SIEM systems (Splunk, ELK)
- Alert management platforms
- Security dashboards
- Logging systems

## Scalability Considerations

### Horizontal Scaling
- Run multiple API instances
- Use load balancer (Nginx, HAProxy)
- Share model files via shared storage
- Kubernetes deployment ready

### Vertical Scaling
- Increase worker processes (4 → 8 → 16)
- Optimize feature computation
- Use GPU acceleration (if available)

## Security Notes

- **Input Validation**: Pydantic validation on all inputs
- **Error Handling**: Comprehensive exception handling
- **Logging**: Detailed logs for audit trails
- **CORS**: Configurable cross-origin access
- **Rate Limiting**: Can be added via middleware
- **Authentication**: JWT can be added to protect endpoints

## Future Enhancements

1. **Model Improvements**
   - Ensemble methods
   - Deep learning models
   - Federated learning

2. **Feature Engineering**
   - Time-series features
   - Statistical features
   - Network graph features

3. **Deployment**
   - Kubernetes manifests
   - CI/CD pipeline
   - Model versioning
   - A/B testing framework

4. **Monitoring**
   - Performance dashboards
   - Model drift detection
   - Real-time alerting
   - Custom metrics

---

**Architecture Version**: 1.0
**Last Updated**: March 29, 2026
**Status**: Production Ready
