import sqlite3
import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).resolve().parent.parent / 'data' / 'alerts.db'

def init_db():
    """Initialise the SQLite database and create the alerts table."""
    os.makedirs(DB_PATH.parent, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id TEXT PRIMARY KEY,
            timestamp TEXT NOT NULL,
            attack_type TEXT NOT NULL,
            src_ip TEXT,
            dst_ip TEXT,
            severity TEXT NOT NULL,
            confidence REAL,
            anomaly_score REAL,
            message TEXT
        )
    ''')
    
    # Create indexes for efficient querying
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON alerts(timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_severity ON alerts(severity)')
    
    conn.commit()
    conn.close()
    logger.info(f"Database initialised at {DB_PATH}")

def save_alert(alert_data: Dict[str, Any]):
    """Save an alert dictionary to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO alerts (
                id, timestamp, attack_type, src_ip, dst_ip, 
                severity, confidence, anomaly_score, message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            alert_data.get('id'),
            alert_data.get('timestamp', datetime.now(timezone.utc).isoformat()),
            alert_data.get('attack_type'),
            alert_data.get('src_ip', '—'),
            alert_data.get('dst_ip', '—'),
            alert_data.get('severity', 'LOW'),
            alert_data.get('confidence', 0.0),
            alert_data.get('anomaly_score', 0.0),
            alert_data.get('message', '')
        ))
        conn.commit()
    except sqlite3.Error as e:
        logger.error(f"Failed to save alert to database: {e}")
    finally:
        conn.close()

def get_recent_alerts(limit: int = 100) -> List[Dict[str, Any]]:
    """Fetch the most recent alerts from the database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    
    conn.close()
    return [dict(row) for row in rows]
