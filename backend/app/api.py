import os
import io
import time
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Query
from fastapi.responses import JSONResponse

from app.schemas import (
    PredictionRequest, PredictionResponse, AnomalyResponse,
    ExplainResponse, HealthResponse, FeatureImpact,
    BulkAnalysisResponse, BulkItem
)
from services.model_service import model_service
from services.alert_service import alert_service
from services.capture_service import capture_service
from utils.data_cleaner import DataCleaner, preprocess_batch
from utils.schema import STANDARD_FEATURES

logger = logging.getLogger(__name__)
router = APIRouter()

# ── Health & Status ──────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse, tags=["Status"])
async def health_check():
    """Liveness + readiness probe."""
    return HealthResponse(
        status="healthy" if model_service.is_ready else "degraded",
        models_loaded=model_service.is_ready,
        version="2.0.0",
        models={
            "classifier":       model_service.classifier is not None,
            "anomaly_detector": model_service.anomaly_detector is not None,
            "scaler":           model_service.scaler is not None,
            "label_encoder":    model_service.label_encoder is not None,
        },
    )

@router.get("/stats", tags=["Status"])
async def get_stats():
    """Real-time traffic statistics snapshot."""
    return alert_service.get_stats()

# ── Alerts & History ──────────────────────────────────────────────────────────

@router.get("/alerts", tags=["Alerts"])
async def get_alerts():
    """Get the latest alerts (in-memory)."""
    return alert_service.get_latest_alerts()

@router.get("/history", tags=["Alerts"])
async def get_history(limit: int = 100):
    """Fetch historical alerts from the SQLite database."""
    return alert_service.get_history(limit)

# ── Inference Endpoints ───────────────────────────────────────────────────────

@router.post("/predict", response_model=PredictionResponse, tags=["Inference"])
async def predict_flow(request: PredictionRequest):
    """Classify network traffic and assess risk."""
    if not model_service.is_ready:
        raise HTTPException(status_code=503, detail="Models not loaded")
        
    features = [
        request.duration,
        request.packet_count,
        request.byte_count,
        request.src_port,
        request.dst_port,
        request.protocol
    ]
    
    try:
        res = model_service.predict(features)
        alert_service.update_traffic_stats(1)
        
        if res['prediction'].lower() != 'normal' or res['risk_level'] != 'LOW':
            alert_service.add_alert(
                attack_type=res['prediction'],
                severity=res['risk_level'],
                confidence=res['confidence'],
                anomaly_score=res['anomaly_score'],
                message=f"Manual prediction: {res['prediction']}",
                src_ip=request.src_ip,
                dst_ip=request.dst_ip
            )
            
        return PredictionResponse(
            prediction=res['prediction'],
            alert=res['prediction'].lower() != 'normal',
            message=f"{res['prediction'].upper()} risk detected" if res['prediction'].lower() != 'normal' else "Normal traffic",
            confidence=res['confidence'],
            anomaly_score=res['anomaly_score'],
            is_anomaly=res['is_anomaly'],
            risk_level=res['risk_level'],
            risk_score=res['risk_score'],
        )
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/anomaly", response_model=AnomalyResponse, tags=["Inference"])
async def detect_anomaly_flow(request: PredictionRequest):
    """Check for statistical anomalies."""
    if not model_service.is_ready:
        raise HTTPException(status_code=503, detail="Models not loaded")
         
    features = [request.duration, request.packet_count, request.byte_count,
                 request.src_port, request.dst_port, request.protocol]
    res = model_service.predict(features)
    
    return AnomalyResponse(
        anomaly_score=res['anomaly_score'],
        is_anomaly=res['is_anomaly'],
        threshold=-0.5,
        prediction=1 if not res['is_anomaly'] else -1
    )

@router.post("/explain", response_model=ExplainResponse, tags=["Explainability"])
async def explain_flow(request: PredictionRequest):
    """Explain why a specific traffic pattern was flagged."""
    if not model_service.is_ready:
        raise HTTPException(status_code=503, detail="Models not loaded")
        
    features = [request.duration, request.packet_count, request.byte_count,
                 request.src_port, request.dst_port, request.protocol]
    
    try:
        res = model_service.predict(features)
        expl = model_service.explain(features)
        f_imp = [FeatureImpact(feature=f['feature'], importance=f['importance']) for f in expl['top_features']]
        
        return ExplainResponse(
            prediction=res['prediction'],
            confidence=res['confidence'],
            feature_importance=f_imp,
            reason=expl['reason']
        )
    except Exception as e:
        logger.error(f"Explanation failed: {e}")
        raise HTTPException(status_code=500, detail="Explanation failed.")

# ── Bulk Analysis ─────────────────────────────────────────────────────────────

@router.post("/analyze-csv", response_model=BulkAnalysisResponse, tags=["Bulk Analysis"])
async def analyze_csv(file: UploadFile = File(...), dataset_type: str = "CIC-IDS-2017"):
    """Perform bulk vectorized inference on a CSV dataset file."""
    if not model_service.is_ready:
        raise HTTPException(status_code=503, detail="Models not loaded. Please train models first.")
         
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a .csv file.")
        
    try:
        content = await file.read()
        df = pd.read_csv(io.BytesIO(content))
        logger.info(f"Bulk analysis: loaded {len(df)} rows, {len(df.columns)} cols from '{file.filename}'")

        # 1. Clean and map to standard schema
        cleaner = DataCleaner(dataset_type)
        cleaned_df = cleaner.clean(df)

        # 2. Extract feature matrix (drop label column if present)
        X = cleaned_df.drop(columns=['Label'], errors='ignore').values  # shape (N, 6)
        n_rows = len(X)

        if n_rows == 0:
            raise ValueError("CSV contains no valid rows after cleaning.")

        # 3. Batch predict (vectorized — no row-by-row loops)
        batch_results = model_service.predict_batch(X.tolist())

        # 4. Aggregate results
        results: List[BulkItem] = []
        total_attacks = 0
        attack_dist: Dict[str, int] = {}
        top_feature_names = STANDARD_FEATURES[:3]  # duration, packet_count, byte_count

        for i, res in enumerate(batch_results):
            label = res['prediction']
            if label.lower() != 'normal':
                total_attacks += 1
                attack_dist[label] = attack_dist.get(label, 0) + 1

            feature_subset = {k: float(v) for k, v in zip(top_feature_names, X[i][:3])}

            results.append(BulkItem(
                row_index=i,
                prediction=label,
                confidence=res['confidence'],
                anomaly_score=res.get('anomaly_score', 0.0),
                is_anomaly=res.get('is_anomaly', False),
                risk_level=res['risk_level'],
                features=feature_subset
            ))

        logger.info(f"Bulk analysis complete: {n_rows} rows, {total_attacks} attacks found.")

        return BulkAnalysisResponse(
            total_processed=n_rows,
            total_attacks=total_attacks,
            anomaly_rate=total_attacks / n_rows if n_rows > 0 else 0.0,
            attack_distribution=attack_dist,
            top_threats=results[:50]
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Bulk analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

# ── Real-Time Packet Capture ───────────────────────────────────────────────────

@router.get("/interfaces", tags=["Real-time"])
async def get_interfaces():
    """List available network interfaces."""
    return capture_service.list_interfaces()

@router.post("/start-capture", tags=["Real-time"])
async def start_capture(interface: str):
    """Start real-time sniffing and analysis on selected interface."""
    capture_service.start_capture(interface)
    return {"status": "started", "interface": interface}

@router.post("/stop-capture", tags=["Real-time"])
async def stop_capture():
    """Stop the active real-time capture session."""
    capture_service.stop_capture()
    return {"status": "stopped"}

@router.get("/capture-status", tags=["Real-time"])
async def get_capture_status():
    """Check if sniffer is running."""
    return {
        "is_running": capture_service.sniff_thread is not None and capture_service.sniff_thread.is_alive(),
        "active_interface": capture_service.active_interface
    }

@router.get("/traffic", tags=["Real-time"])
async def get_recent_traffic(
    limit: int = Query(default=100, ge=1, le=500, description="Max flows to return"),
    offset: int = Query(default=0, ge=0, description="Number of records to skip"),
):
    """
    Return paginated recent captured network flows.

    Response shape:
    ```json
    {
      "total": 42,
      "limit": 100,
      "offset": 0,
      "data": [ {...flow...}, ... ]
    }
    ```
    """
    return capture_service.get_recent_traffic(limit=limit, offset=offset)
