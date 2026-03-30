import os
import sys
import time
import requests
import logging
from collections import defaultdict
from threading import Thread

try:
    from scapy.all import sniff, IP, TCP, UDP
except ImportError:
    print("Scapy not found. Install it via 'pip install scapy'")
    sys.exit(1)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

API_URL = "http://127.0.0.1:8000/predict"
packet_count_total = 0

class FlowTracker:
    def __init__(self):
        self.flows = defaultdict(self.new_flow)
        
    def new_flow(self):
        return {
            'start_time': time.time(),
            'last_time': time.time(),
            'packet_count': 0,
            'byte_count': 0,
            'src_port': 0,
            'dst_port': 0,
            'protocol': 0
        }

tracker = FlowTracker()
stats = {'packets': 0}

def process_packet(packet):
    """Callback function for each captured packet, aggregating them into TCP/UDP flows."""
    if not packet.haslayer(IP):
        return
        
    stats['packets'] += 1
    if stats['packets'] % 10 == 0:
        print(f"[*] Processed {stats['packets']} packets...", end='\r')
        
    ip = packet[IP]
    src_ip = ip.src
    dst_ip = ip.dst
    proto = ip.proto
    
    src_port = 0
    dst_port = 0
    if packet.haslayer(TCP):
        src_port = packet[TCP].sport
        dst_port = packet[TCP].dport
    elif packet.haslayer(UDP):
        src_port = packet[UDP].sport
        dst_port = packet[UDP].dport
        
    # Define a bidirectional flow key
    flow_key = tuple(sorted([src_ip, dst_ip])) + tuple(sorted([src_port, dst_port])) + (proto,)
    flow = tracker.flows[flow_key]
    
    flow['packet_count'] += 1
    flow['byte_count'] += len(packet)
    flow['last_time'] = time.time()
    
    # We maintain the actual ports for the prediction features
    flow['src_port'] = src_port
    flow['dst_port'] = dst_port
    flow['protocol'] = proto
    
def flow_exporter():
    """Background thread that flushes inactive or large flows to the AI Engine natively."""
    while True:
        time.sleep(2)
        now = time.time()
        flows_to_export = []
        keys_to_delete = []
        
        for key, flow in tracker.flows.items():
            duration_s = flow['last_time'] - flow['start_time']
            # Export flows with at least 5 packets or inactive for 2 seconds
            if flow['packet_count'] >= 5 or (now - flow['last_time'] > 2):
                duration_ms = duration_s * 1000.0
                
                payload = {
                    "duration": float(duration_ms),
                    "packet_count": float(flow['packet_count']),
                    "byte_count": float(flow['byte_count']),
                    "src_ip": flow['src_ip'],
                    "dst_ip": flow['dst_ip'],
                    "src_port": float(flow['src_port']),
                    "dst_port": float(flow['dst_port']),
                    "protocol": float(flow['protocol'])
                }
                flows_to_export.append(payload)
                keys_to_delete.append(key)
                
        # Send exported flows
        for f in flows_to_export:
            try:
                requests.post(API_URL, json=f, timeout=1)
            except requests.RequestException:
                pass
                
        # Cleanup memory
        for k in keys_to_delete:
            del tracker.flows[k]

if __name__ == "__main__":
    print("\n" + "="*50)
    print("🚀 NIDS LIVE PACKET SNIFFER ACTIVATED 🚀")
    print("="*50)
    print(f"[*] Forwarding calculated flow features to {API_URL}")
    print("[!] Ensure you are running as Administrator/Root to capture raw sockets.\n")
    
    # Start background exporter
    t = Thread(target=flow_exporter, daemon=True)
    t.start()
    
    try:
        # Sniff on the default active interface indefinitely
        try:
            sniff(prn=process_packet, store=False)
        except Exception as e:
            print(f"\n[!] CRITICAL ERROR during sniffing: {e}")
            if "perm" in str(e).lower():
                print("[!] HINT: Right-click your terminal and select 'Run as Administrator'.")
            elif "npcap" in str(e).lower() or "winpcap" in str(e).lower():
                print("[!] HINT: Npcap is required on Windows. Download it from https://npcap.com/")
            else:
                print("[!] Please ensure Npcap is installed and you have Administrator privileges.")
    except KeyboardInterrupt:
        print("\n[*] Stopping Sniffer. Shutting down gracefully.")
    except Exception as e:
        print(f"\n[!] Error capturing packets: {e}")
        print("[!] Usually this means you didn't run the terminal as Administrator.")
