import logging
import uuid
import time
from datetime import datetime, timezone
from collections import deque
from typing import List, Dict, Any, Optional
from app.database import save_alert, get_recent_alerts, init_db

logger = logging.getLogger(__name__)

class AlertService:
    """Manages the in-memory and persistent storage of alerts."""
    
    def __init__(self, max_memory_alerts: int = 150):
        self.in_memory_alerts = deque(maxlen=max_memory_alerts)
        self.stats = {
            'total_packets':      0,
            'total_attacks':      0,
            'packets_per_minute': 0.0,
            'active_connections': 0,
            'attack_distribution': {},
            'risk_distribution':   {'LOW': 0, 'MEDIUM': 0, 'HIGH': 0},
            '_window_start': time.time(),
            '_window_count': 0,
        }
        init_db() # Ensure database is ready
        
    def add_alert(self, 
                  attack_type: str, 
                  severity: str, 
                  confidence: float, 
                  anomaly_score: float, 
                  message: str,
                  src_ip: Optional[str] = None,
                  dst_ip: Optional[str] = None) -> Dict[str, Any]:
        """Add a new alert to both in-memory and persistent storage."""
        
        # Generate structured alert
        alert = {
            "id":            f"alrt-{int(time.time()*1000)}-{uuid.uuid4().hex[:6]}",
            "timestamp":     datetime.now(timezone.utc).isoformat(),
            "attack_type":   attack_type,
            "src_ip":        src_ip or "—",
            "dst_ip":        dst_ip or "—",
            "severity":      severity,
            "confidence":    confidence,
            "anomaly_score": anomaly_score,
            "message":       message,
        }
        
        # 1. Store in-memory
        self.in_memory_alerts.append(alert)
        
        # 2. Update stats
        self.stats['total_attacks'] += 1
        self.stats['attack_distribution'][attack_type] = self.stats['attack_distribution'].get(attack_type, 0) + 1
        self.stats['risk_distribution'][severity] = self.stats['risk_distribution'].get(severity, 0) + 1
        
        # 3. Persist to SQLite
        save_alert(alert)
        
        logger.info(f"Generated alert: {attack_type} ({severity})")
        return alert

    def get_latest_alerts(self, count: int = 50) -> List[Dict[str, Any]]:
        """Fetch alerts from in-memory (most recent)."""
        return list(self.in_memory_alerts)[-count:][::-1]

    def get_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Fetch historical alerts from the database."""
        return get_recent_alerts(limit)
    
    def update_traffic_stats(self, packet_count: int = 1):
        """Update global traffic metrics (packets processed)."""
        self.stats['total_packets'] += packet_count
        self.stats['_window_count'] += packet_count
        
        # Periodically recalculate packets per minute
        now = time.time()
        elapsed = now - self.stats['_window_start']
        if elapsed > 10: # recalculate every 10s
            self.stats['packets_per_minute'] = (self.stats['_window_count'] / elapsed * 60)
            # We don't reset _window_start here, it's a moving window? 
            # Or just for this session? For now, keep it simple.
            
    def get_stats(self) -> Dict[str, Any]:
        """Return the current system statistcs snapshot."""
        now = time.time()
        elapsed = now - self.stats['_window_start']
        ppm = (self.stats['_window_count'] / elapsed * 60) if elapsed > 0 else 0.0
        
        anomaly_rate = (
            self.stats['total_attacks'] / self.stats['total_packets']
            if self.stats['total_packets'] > 0 else 0.0
        )
        
        return {
            "total_packets":       self.stats['total_packets'],
            "total_attacks":       self.stats['total_attacks'],
            "anomaly_rate":        round(anomaly_rate, 6),
            "normal_traffic_count": max(0, self.stats['total_packets'] - self.stats['total_attacks']),
            "packets_per_minute":  round(ppm, 2),
            "attack_distribution": self.stats['attack_distribution'],
            "risk_distribution":   self.stats['risk_distribution'],
        }

# Global instance for easy access
alert_service = AlertService()
