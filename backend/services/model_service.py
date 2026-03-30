import logging
import joblib
import numpy as np
import shap
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import HTTPException, status
from utils.schema import STANDARD_FEATURES
from services.alert_service import alert_service

logger = logging.getLogger(__name__)

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / 'models'
DATA_DIR = BASE_DIR / 'data' / 'output'

class ModelService:
    """Singleton service for ML model lifecycle and inference."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        self.classifier = None
        self.anomaly_detector = None
        self.scaler = None
        self.label_encoder = None
        self.explainer = None
        
        self.is_ready = False
        self.load_models()
        self._initialized = True

    def load_models(self):
        """Load all model artifacts from disk."""
        logger.info("Loading ML models...")
        
        try:
            self.classifier = joblib.load(MODELS_DIR / 'classifier.pkl')
            self.anomaly_detector = joblib.load(MODELS_DIR / 'anomaly.pkl')
            self.scaler = joblib.load(DATA_DIR / 'scaler.pkl')
            self.label_encoder = joblib.load(DATA_DIR / 'label_encoder.pkl')
            
            self.is_ready = True
            logger.info("All models loaded successfully.")
            
            # Initialize SHAP
            try:
                self.explainer = shap.TreeExplainer(self.classifier)
                logger.info("SHAP TreeExplainer initialised.")
            except Exception as e:
                logger.warning(f"SHAP explainer failed: {e}")
                
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            self.is_ready = False

    def predict(self, feature_vector: List[float]) -> Dict[str, Any]:
        """Perform unified classification and anomaly detection."""
        if not self.is_ready:
            raise HTTPException(status_code=503, detail="Models not loaded")
            
        X = np.array([feature_vector])
        X_scaled = self.scaler.transform(X)
        
        # 1. Classification
        pred_enc = self.classifier.predict(X_scaled)[0]
        probs = self.classifier.predict_proba(X_scaled)[0]
        confidence = float(np.max(probs))
        label = self.label_encoder.inverse_transform([pred_enc])[0]
        
        # 2. Anomaly Detection
        anom_score = float(self.anomaly_detector.score_samples(X_scaled)[0])
        is_anomaly = bool(self.anomaly_detector.predict(X_scaled)[0] == -1)
        
        # 3. Risk Assessment
        risk = self._assess_risk(label, confidence, is_anomaly, anom_score)
        
        return {
            "prediction": label,
            "confidence": confidence,
            "anomaly_score": anom_score,
            "is_anomaly": is_anomaly,
            "risk_level": risk['level'],
            "risk_score": risk['score']
        }

    def predict_batch(self, feature_matrix: List[List[float]]) -> List[Dict[str, Any]]:
        """Perform batch predictions on a matrix of feature vectors.
        Returns a list of prediction dictionaries matching the single predict output.
        """
        if not self.is_ready:
            raise HTTPException(status_code=503, detail="Models not loaded")
        
        X = np.array(feature_matrix)
        X_scaled = self.scaler.transform(X)
        
        # Classification
        pred_enc = self.classifier.predict(X_scaled)
        probs = self.classifier.predict_proba(X_scaled)
        confidences = np.max(probs, axis=1)
        labels = self.label_encoder.inverse_transform(pred_enc)
        
        # Anomaly detection
        anom_scores = self.anomaly_detector.score_samples(X_scaled)
        is_anomalies = self.anomaly_detector.predict(X_scaled) == -1
        
        results = []
        for i in range(len(X)):
            risk = self._assess_risk(labels[i], float(confidences[i]), bool(is_anomalies[i]), float(anom_scores[i]))
            results.append({
                "prediction": labels[i],
                "confidence": float(confidences[i]),
                "anomaly_score": float(anom_scores[i]),
                "is_anomaly": bool(is_anomalies[i]),
                "risk_level": risk['level'],
                "risk_score": risk['score']
            })
        return results

    def explain(self, feature_vector: List[float]) -> Dict[str, Any]:
        """Generate SHAP-based explanation for a prediction."""
        if not self.explainer:
             raise HTTPException(status_code=503, detail="SHAP not available")
             
        X = np.array([feature_vector])
        X_scaled = self.scaler.transform(X)
        
        shap_values = self.explainer.shap_values(X_scaled)
        
        # Extract values for the winning class
        pred_idx = self.classifier.predict(X_scaled)[0]
        
        if isinstance(shap_values, list):
            vals = shap_values[int(pred_idx)][0]
        else:
            # Handle newer shap versions or binary classification
            if shap_values.ndim == 3:
                vals = shap_values[0, :, int(pred_idx)]
            else:
                vals = shap_values[0]

        impacts = []
        for name, val in zip(STANDARD_FEATURES, vals):
            impacts.append({
                "feature": name,
                "importance": float(abs(val)),
                "contribution": float(val)
            })
            
        # Sort by importance
        impacts.sort(key=lambda x: x['importance'], reverse=True)
        
        return {
            "top_features": impacts[:5],
            "reason": self._generate_reason(impacts[:3])
        }

    def _assess_risk(self, label: str, confidence: float, is_anomaly: bool, anom_score: float) -> Dict[str, Any]:
        """Combine classification and anomaly detection into a risk level."""
        # HIGY if anomaly is detected or it's a known attack with high confidence
        if is_anomaly or (label.lower() != 'normal' and confidence > 0.85):
            return {"level": "HIGH", "score": 0.9}
        
        # MEDIUM if it's a known attack but low confidence
        if label.lower() != 'normal':
            return {"level": "MEDIUM", "score": 0.6}
            
        # LOW for normal traffic
        return {"level": "LOW", "score": 0.1}

    def _generate_reason(self, top_impacts: List[Dict]) -> str:
        features = [i['feature'].replace('_', ' ') for i in top_impacts]
        return f"High contribution from: {', '.join(features)}."

# Global singleton instance
model_service = ModelService()
