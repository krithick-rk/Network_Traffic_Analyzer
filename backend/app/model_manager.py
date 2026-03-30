import logging
import time
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from collections import deque

import numpy as np
import joblib
from fastapi import HTTPException, status

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False

from .schemas import PredictionRequest

logger = logging.getLogger(__name__)

# Resolve base paths
SCRIPT_DIR  = Path(__file__).resolve().parent.parent
MODELS_DIR  = SCRIPT_DIR / 'models'
OUTPUT_DIR  = SCRIPT_DIR / 'data' / 'output'

# Global in-memory storage for endpoints
alert_store:   deque = deque(maxlen=200)
traffic_store: deque = deque(maxlen=150)
stats: dict = {
    'total_packets':      0,
    'total_attacks':      0,
    'packets_per_minute': 0.0,
    'active_connections': 0,
    'attack_distribution': {},
    'risk_distribution':   {'LOW': 0, 'MEDIUM': 0, 'HIGH': 0},
    '_window_start': time.time(),
    '_window_count': 0,
}


class ModelManager:
    """Loads and runs all ML inference components."""

    ANOMALY_THRESHOLD   = -0.5
    CONFIDENCE_THRESHOLD = 0.85

    FEATURE_NAMES = ['duration', 'packet_count', 'byte_count', 'src_port', 'dst_port', 'protocol']

    def __init__(self):
        self.models_dir = MODELS_DIR
        self.data_dir   = OUTPUT_DIR

        self.classifier       = None
        self.anomaly_detector = None
        self.scaler           = None
        self.label_encoder    = None
        self.explainer        = None

        self.models_loaded = False
        self.load_errors: List[str] = []

    def load_models(self) -> bool:
        """Attempt to load all artifacts. Soft fails if items are missing."""
        logger.info("="*60)
        logger.info("Loading ML models and preprocessing artifacts ...")
        logger.info(f"  models dir : {self.models_dir}")
        logger.info(f"  output dir : {self.data_dir}")

        def _load(path: Path, label: str):
            if path.exists():
                obj = joblib.load(path)
                logger.info(f"  [OK] Loaded {label} from {path}")
                return obj
            else:
                msg = f"  [FAIL] {label} not found: {path}"
                logger.error(msg)
                self.load_errors.append(msg)
                return None

        self.classifier       = _load(self.models_dir / 'classifier.pkl',     'classifier')
        self.anomaly_detector = _load(self.models_dir / 'anomaly.pkl',        'anomaly detector')
        self.scaler           = _load(self.data_dir   / 'scaler.pkl',         'scaler')
        self.label_encoder    = _load(self.data_dir   / 'label_encoder.pkl',  'label encoder')

        all_loaded = all([
            self.classifier is not None,
            self.anomaly_detector is not None,
            self.scaler is not None,
            self.label_encoder is not None,
        ])
        self.models_loaded = all_loaded

        if all_loaded:
            logger.info("All basic models loaded successfully.")
            if SHAP_AVAILABLE:
                try:
                    self.explainer = shap.TreeExplainer(self.classifier)
                    logger.info("SHAP TreeExplainer ready.")
                except Exception as exc:
                    logger.warning(f"SHAP explainer init failed: {exc}")
        else:
            logger.warning("Some models missing. Server will start in degraded state.")

        return all_loaded

    def _build_feature_array(self, req: PredictionRequest) -> np.ndarray:
        return np.array([[
            req.duration, req.packet_count, req.byte_count,
            req.src_port, req.dst_port, req.protocol,
        ]], dtype=np.float64)

    def _require_models(self):
        if not self.models_loaded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="ML models not loaded. Run preprocessing and training scripts."
            )

    def predict(self, features: np.ndarray) -> Dict[str, Any]:
        features_scaled = self.scaler.transform(features)
        pred_enc        = self.classifier.predict(features_scaled)[0]
        probs           = self.classifier.predict_proba(features_scaled)[0]
        confidence      = float(np.max(probs))
        label           = self.label_encoder.inverse_transform([pred_enc])[0]

        return {
            'prediction':       label,
            'confidence':       confidence,
            'pred_encoded':     int(pred_enc),
            'probabilities':    probs,
        }

    def detect_anomaly(self, features: np.ndarray) -> Dict[str, Any]:
        features_scaled = self.scaler.transform(features)
        score           = float(self.anomaly_detector.score_samples(features_scaled)[0])
        pred            = int(self.anomaly_detector.predict(features_scaled)[0])
        is_anomaly      = pred == -1

        return {
            'anomaly_score': score,
            'is_anomaly':    is_anomaly,
            'threshold':     self.ANOMALY_THRESHOLD,
            'prediction':    pred,
        }

    def assess_risk(
        self, prediction: str, confidence: float, is_anomaly: bool, anomaly_score: float
    ) -> Dict[str, Any]:
        if is_anomaly or anomaly_score < self.ANOMALY_THRESHOLD:
            return {'risk_level': 'HIGH', 'risk_score': 0.90}
        if prediction.lower() != 'normal':
            if confidence < self.CONFIDENCE_THRESHOLD:
                return {'risk_level': 'HIGH', 'risk_score': 0.80}
            return {'risk_level': 'MEDIUM', 'risk_score': float(min(1.0, 0.5 + confidence * 0.3))}
        return {'risk_level': 'LOW', 'risk_score': float(confidence * 0.1)}

    def explain(self, features: np.ndarray, prediction: str, confidence: float) -> Dict[str, Any]:
        if not SHAP_AVAILABLE or self.explainer is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="SHAP explainability not available. pip install shap"
            )
        features_scaled = self.scaler.transform(features)
        pred_enc        = self.classifier.predict(features_scaled)[0]
        shap_values     = self.explainer.shap_values(features_scaled)

        if isinstance(shap_values, list):
            vals = shap_values[int(pred_enc)][0]
        else:
            vals = shap_values[0, :, int(pred_enc)] if shap_values.ndim == 3 else shap_values[0]

        abs_vals = np.abs(vals)
        impacts  = sorted(
            [{'name': n, 'shap': float(v), 'abs': float(a)}
             for n, v, a in zip(self.FEATURE_NAMES, vals, abs_vals)],
            key=lambda x: x['abs'], reverse=True,
        )
        reason = self._generate_reason(prediction, impacts[:3], features[0], confidence)
        return {'impacts': impacts, 'reason': reason}

    def _generate_reason(self, prediction: str, top: List[Dict], raw: np.ndarray, confidence: float) -> str:
        parts = []
        feat_map = {n: raw[i] for i, n in enumerate(self.FEATURE_NAMES)}

        for f in top[:3]:
            name = f['name']
            val  = feat_map.get(name, 0)
            if name == 'byte_count':
                parts.append(f"high byte count ({val:.0f})" if val > 100_000 else f"byte count of {val:.0f}")
            elif name == 'packet_count':
                parts.append(f"excessive pkt count ({val:.0f})" if val > 1000 else f"pkt count of {val:.0f}")
            elif name == 'duration':
                parts.append(f"prolonged flow ({val:.0f}ms)" if val > 100_000 else f"flow dur {val:.0f}ms")
            elif name == 'dst_port':
                pname = {80: 'HTTP(80)', 443: 'HTTPS(443)', 22: 'SSH(22)'}.get(int(val), f"port {int(val)}")
                parts.append(pname)
            elif name == 'protocol':
                pname = {6: 'TCP', 17: 'UDP', 1: 'ICMP'}.get(int(val), f"proto {int(val)}")
                parts.append(f"{pname} traffic")
            elif name == 'src_port':
                parts.append(f"src port {int(val)}")

        body = (', '.join(parts[:-1]) + ' and ' + parts[-1]) if len(parts) >= 2 else (parts[0] if parts else "pattern")
        if prediction.lower() == 'normal':
            return f"Normal traffic: {body.capitalize()} ({confidence:.0%} conf)."
        return f"{body.capitalize()} indicate {prediction.upper()} attack ({confidence:.0%} conf)."
