import time
import logging
import psutil
import threading
from scapy.all import sniff, IP, TCP, UDP, ICMP
from typing import Dict, Any, List, Optional
from datetime import datetime
from services.model_service import model_service
from services.alert_service import alert_service

logger = logging.getLogger(__name__)

class CaptureService:
    """Manages real-time packet capture and flow aggregation."""
    
    def __init__(self):
        self.stop_sniffing = threading.Event()
        self.sniff_thread = None
        
        # Flow Tracking: Key is (src_ip, dst_ip, src_port, dst_port, protocol)
        self.flows = {}
        self.flow_lock = threading.Lock()
        
        # Store recent flows for UI (max 100)
        from collections import deque
        self.traffic_store = deque(maxlen=100)
        
        # Windows-specific interface name mapping (Friendly Name -> Scapy Device String)
        self.iface_map = {}
        self._refresh_iface_map()
        
        # Mapping to feature schema
        self.active_interface = None

    def _refresh_iface_map(self):
        """Update the mapping between friendly names and Scapy-specific device strings."""
        from scapy.all import get_working_ifaces
        try:
            self.iface_map = {iface.name: iface.network_name for iface in get_working_ifaces() if iface.network_name}
        except Exception as e:
            logger.warning(f"Failed to refresh Scapy interface map: {e}")

    def get_recent_traffic(self, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """Return paginated recent flow data.

        Parameters
        ----------
        limit: int, optional
            Maximum number of flow records to return (default 100).
        offset: int, optional
            Number of records to skip from the most recent (default 0).
        """
        with self.flow_lock:
            total = len(self.traffic_store)
            # Ensure offset within bounds
            if offset < 0:
                offset = 0
            if limit < 1:
                limit = 1
            # Slice from most recent backwards
            # traffic_store is ordered oldest->newest, so we reverse for recent first
            recent = list(reversed(self.traffic_store))
            sliced = recent[offset:offset + limit]
            return {
                "total": total,
                "limit": limit,
                "offset": offset,
                "data": sliced
            }


    # Existing methods unchanged ...
        
    def list_interfaces(self) -> List[Dict[str, str]]:
        """Return available network interfaces with descriptions."""
        import socket
        interfaces = []
        try:
            # On Windows, psutil families can be tricky. We'll look for any adapter 
            # with a valid IPv4 that isn't the loopback if possible.
            for iface, addrs in psutil.net_if_addrs().items():
                ipv4 = None
                for addr in addrs:
                    # Check for IPv4 (typically family 2 or AF_INET)
                    if getattr(addr.family, 'name', '') == 'AF_INET' or addr.family == socket.AF_INET or addr.family == 2:
                        ipv4 = addr.address
                        break
                
                # We show all interfaces that have an address or are common hardware names
                if ipv4 or any(kw in iface.lower() for kw in ['wi-fi', 'ethernet', 'wlan', 'lan']):
                    interfaces.append({
                        "name": iface,
                        "address": ipv4 or "N/A",
                        "description": f"{iface} ({ipv4 or 'No IP'})"
                    })
        except Exception as e:
            logger.error(f"Error listing interfaces: {e}")
            
        return interfaces

    def start_capture(self, interface: str):
        """Start the sniffing thread on a specific interface."""
        if self.sniff_thread and self.sniff_thread.is_alive():
            logger.warning("Capture already running. Stopping previous session.")
            self.stop_capture()
        
        # Use mapped interface name for Scapy if available (critical for Windows)
        scapy_iface = self.iface_map.get(interface, interface)
        self.active_interface = interface
        self.stop_sniffing.clear()
        self.flows = {} # Reset flows for new capture
        self.traffic_store.clear() # Reset UI store
        
        self.sniff_thread = threading.Thread(
            target=self._run_sniff, 
            args=(scapy_iface,), 
            daemon=True
        )
        self.sniff_thread.start()
        logger.info(f"Started capture on {interface} (Scapy ID: {scapy_iface})")

    def stop_capture(self):
        """Stop the sniffing thread."""
        self.stop_sniffing.set()
        if self.sniff_thread:
            self.sniff_thread.join(timeout=2.0)
        logger.info("Stopped capture.")

    def _run_sniff(self, interface: str):
        """Internal sniffing loop."""
        try:
            # Note: filter for IP traffic to avoid non-IP packets
            sniff(
                iface=interface,
                prn=self._process_packet,
                stop_filter=lambda x: self.stop_sniffing.is_set(),
                store=0,
                filter="ip"
            )
        except Exception as e:
            logger.error(f"Sniffing error: {e}")

    def _process_packet(self, pkt):
        """Extract features from packet and update flow state."""
        if IP not in pkt:
            return
            
        src_ip = pkt[IP].src
        dst_ip = pkt[IP].dst
        proto = pkt[IP].proto
        size = len(pkt)
        
        src_port = 0
        dst_port = 0
        
        if TCP in pkt:
            src_port = pkt[TCP].sport
            dst_port = pkt[TCP].dport
        elif UDP in pkt:
            src_port = pkt[UDP].sport
            dst_port = pkt[UDP].dport
            
        # 1. Flow Key
        flow_key = (src_ip, dst_ip, src_port, dst_port, proto)
        
        with self.flow_lock:
            if flow_key not in self.flows:
                self.flows[flow_key] = {
                    "start_time": time.time(),
                    "last_seen": time.time(),
                    "packet_count": 0,
                    "byte_count": 0,
                    "src_ip": src_ip,
                    "dst_ip": dst_ip,
                    "src_port": src_port,
                    "dst_port": dst_port,
                    "protocol": proto
                }
            
            flow = self.flows[flow_key]
            flow["packet_count"] += 1
            flow["byte_count"] += size
            flow["last_seen"] = time.time()
            
            # 2. Update global traffic stats
            alert_service.update_traffic_stats(1)
            
            # 3. Update the traffic_store for the UI
            # We add a record if it's the first time we see it, or update existing one's status
            # For simplicity, we just keep the last 100 entries. 
            # If the flow is already in the store, we'll update its packet/byte counts.
            updated_ui_flow = {
                "id": f"{src_ip}-{dst_ip}-{src_port}-{dst_port}-{proto}",
                "timestamp": datetime.fromtimestamp(flow["last_seen"]).isoformat(),
                "src_ip": src_ip,
                "dst_ip": dst_ip,
                "src_port": src_port,
                "dst_port": dst_port,
                "protocol": proto,
                "packet_count": flow["packet_count"],
                "byte_count": flow["byte_count"],
                "duration_ms": (flow["last_seen"] - flow["start_time"]) * 1000
            }
            
            # Check if flow already in store to avoid duplicates in the same poll
            existing_idx = -1
            for idx, stored in enumerate(self.traffic_store):
                if stored["id"] == updated_ui_flow["id"]:
                    existing_idx = idx
                    break
            
            if existing_idx != -1:
                # Update in place (this will keep it in the same position in deque)
                self.traffic_store[existing_idx] = updated_ui_flow
            else:
                self.traffic_store.append(updated_ui_flow)
            
            # 4. Assess the flow periodically (e.g., every 10 packets)
            if flow["packet_count"] % 10 == 0:
                self._analyze_flow(flow)

    def _analyze_flow(self, flow: Dict[str, Any]):
        """Convert flow into feature vector and run prediction."""
        duration_ms = (flow["last_seen"] - flow["start_time"]) * 1000
        
        # Map to standard feature schema
        features = [
            duration_ms,
            float(flow["packet_count"]),
            float(flow["byte_count"]),
            float(flow["src_port"]),
            float(flow["dst_port"]),
            float(flow["protocol"])
        ]
        
        try:
            prediction = model_service.predict(features)
            
            if prediction['risk_level'] != 'LOW':
                # Generate alert
                alert_service.add_alert(
                    attack_type=prediction['prediction'],
                    severity=prediction['risk_level'],
                    confidence=prediction['confidence'],
                    anomaly_score=prediction['anomaly_score'],
                    message=f"Real-time detection on flow from {flow['src_ip']}",
                    src_ip=flow['src_ip'],
                    dst_ip=flow['dst_ip']
                )
        except Exception as e:
            logger.error(f"Flow analysis error: {e}")

# Global singleton instance
capture_service = CaptureService()
