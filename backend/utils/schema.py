from typing import Dict, List

# The unified feature schema used by the entire system
STANDARD_FEATURES = [
    'duration',
    'packet_count',
    'byte_count',
    'src_port',
    'dst_port',
    'protocol'
]

# Mapping for different datasets to the standard schema
DATASET_MAPPINGS = {
    'CIC-IDS-2017': {
        'duration': ['Flow Duration'],
        'packet_count': ['Total Fwd Packets', 'Total Backward Packets'],
        'byte_count': ['Total Length of Fwd Packets', 'Total Length of Bwd Packets'],
        'src_port': ['Source Port'],
        'dst_port': ['Destination Port'],
        'protocol': ['Protocol'],
        'label': 'Label'
    },
    'UNSW-NB15': {
        'duration': ['dur'],
        'packet_count': ['spkts', 'dpkts'],
        'byte_count': ['sbytes', 'dbytes'],
        'src_port': ['sport'],
        'dst_port': ['dport'],
        'protocol': ['proto'],
        'label': 'label' # or 'attack_cat'
    },
    'NSL-KDD': {
        'duration': ['duration'],
        'packet_count': [], # Not directly present as flow count in typical way
        'byte_count': ['src_bytes', 'dst_bytes'],
        'src_port': [],
        'dst_port': [],
        'protocol': ['protocol_type'],
        'label': 'label'
    }
}

# Protocol mapping (common values)
PROTOCOL_MAP = {
    'TCP': 6,
    'UDP': 17,
    'ICMP': 1,
    'ipv6-icmp': 58,
    'gre': 47,
}

def get_protocol_number(proto: str) -> int:
    """Convert protocol string or number to standard integer."""
    if isinstance(proto, (int, float)):
        return int(proto)
    
    if not isinstance(proto, str):
        return 0
    
    proto_upper = proto.strip().upper()
    if proto_upper.isdigit():
        return int(proto_upper)
        
    return PROTOCOL_MAP.get(proto_upper.lower() if 'icmp' in proto_upper.lower() else proto_upper, 0)
