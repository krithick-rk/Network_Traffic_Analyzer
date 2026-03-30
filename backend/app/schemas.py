from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict

class PredictionRequest(BaseModel):
    """Network flow feature vector for prediction / anomaly / explain endpoints."""
    # Identity features
    duration:     float = Field(..., ge=0,     description="Flow duration (ms)")
    packet_count: float = Field(..., ge=0,     description="Total packet count")
    byte_count:   float = Field(..., ge=0,     description="Total byte count")
    src_port:     float = Field(..., ge=0, le=65535, description="Source port")
    dst_port:     float = Field(..., ge=0, le=65535, description="Destination port")
    protocol:     float = Field(..., ge=0, le=255,   description="Protocol (6=TCP, 17=UDP)")

    # Flow frequency features
    count:               float
    srv_count:           float
    serror_rate:         float
    rerror_rate:         float
    same_srv_rate:       float
    diff_srv_rate:       float
    srv_diff_host_rate:  float

    # Destination host features
    dst_host_count:                float
    dst_host_srv_count:            float
    dst_host_same_srv_rate:        float
    dst_host_diff_srv_rate:        float
    dst_host_same_src_port_rate:   float
    dst_host_srv_diff_host_rate:   float
    
    # Optional metadata for telemetry
    src_ip: Optional[str] = None
    dst_ip: Optional[str] = None

class PredictionResponse(BaseModel):
    prediction:    str   = Field(..., description="Predicted attack type")
    alert:         bool  = Field(..., description="True when an attack is detected")
    message:       str   = Field(..., description="Human-readable summary")
    confidence:    float = Field(..., ge=0, le=1, description="Prediction confidence (0-1)")
    anomaly_score: float = Field(..., description="Raw anomaly score")
    is_anomaly:    bool  = Field(..., description="Anomaly flag")
    risk_level:    str   = Field(..., description="LOW / MEDIUM / HIGH")

class ClassifierResponse(BaseModel):
    prediction:    str
    confidence:    float
    risk_score:    float = Field(..., ge=0, le=1)

class AnomalyResponse(BaseModel):
    anomaly_score: float
    is_anomaly:    bool
    threshold:     float
    prediction:    int

class FeatureImpact(BaseModel):
    feature:    str
    importance: float

class ExplainResponse(BaseModel):
    feature_importance: List[FeatureImpact]
    reason:             str
    shap_values:        Dict[str, float]

class HealthResponse(BaseModel):
    status:        str
    models_loaded: bool
    version:       str
    models:        Dict[str, bool]

class BulkItem(BaseModel):
    row_index:     int
    prediction:    str
    confidence:    float
    anomaly_score: float
    is_anomaly:    bool
    risk_level:    str
    # Include only a subset of feature values for readability (e.g., top 3 features)
    features: Optional[Dict[str, float]] = None

class BulkAnalysisResponse(BaseModel):
    total_processed:     int
    total_attacks:       int
    anomaly_rate:        float
    attack_distribution: Dict[str, int]
    top_threats:         List[BulkItem]
    report_file:         Optional[str] = None
