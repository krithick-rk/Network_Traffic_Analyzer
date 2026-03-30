import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

# ── Standard Feature Schema ───────────────────────────────────────────────────
STANDARD_FEATURES = [
    'duration',
    'packet_count',
    'byte_count',
    'src_port',
    'dst_port',
    'protocol'
]

# ── Flexible Column Mapping ───────────────────────────────────────────────────
# Covers CIC-IDS 2017, UNSW-NB15, NSL-KDD and common variants
COLUMN_MAPPINGS = {
    'duration':      ['Flow Duration', 'duration', 'flow_duration', 'dur'],
    'packet_count':  ['Total Fwd Packets', 'Total Backward Packets',
                      'Tot Fwd Pkts', 'Tot Bwd Pkts',
                      'packet_count', 'total_packets', 'spkts', 'dpkts'],
    'byte_count':    ['Total Length of Fwd Packets', 'Total Length of Bwd Packets',
                      'TotLen Fwd Pkts', 'TotLen Bwd Pkts',
                      'bytes', 'byte_count', 'sbytes', 'dbytes',
                      'src_bytes', 'dst_bytes'],
    'src_port':      ['Src Port', 'Source Port', 'src_port', 'source_port', 'sport'],
    'dst_port':      ['Dst Port', 'Destination Port', 'dst_port', 'destination_port', 'dport'],
    'protocol':      ['Protocol', 'protocol', 'proto', 'protocol_type'],
}

# ── Protocol Normalization ────────────────────────────────────────────────────
PROTOCOL_STR_MAP = {
    'tcp': 0, '6': 0,
    'udp': 1, '17': 1,
    'icmp': 2, '1': 2, 'icmpv6': 2, '58': 2,
}


def normalize_protocol(val) -> int:
    """Safely convert protocol names or IANA numbers to 0 (TCP), 1 (UDP), 2 (ICMP)."""
    if isinstance(val, (int, float)) and not np.isnan(float(val)):
        return PROTOCOL_STR_MAP.get(str(int(val)), 0)
    return PROTOCOL_STR_MAP.get(str(val).lower().strip(), 0)


# ── DataCleaner Class ─────────────────────────────────────────────────────────

class DataCleaner:
    """
    Standardises arbitrary network-traffic CSVs into the fixed 6-feature schema.

    Usage
    -----
        cleaner = DataCleaner()              # or DataCleaner("CIC-IDS-2017")
        cleaned_df = cleaner.clean(raw_df)
    """

    def __init__(self, dataset_type: str = None):
        # dataset_type is accepted but currently not used for extra logic;
        # the generic column mapping handles all supported formats.
        self.dataset_type = dataset_type

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _find_columns(self, df: pd.DataFrame, feature: str) -> list:
        """Return DataFrame column names that match `feature` aliases (case-insensitive)."""
        aliases = COLUMN_MAPPINGS.get(feature, [])
        df_cols_lower = {c.strip().lower(): c for c in df.columns}
        found = []
        for alias in aliases:
            original = df_cols_lower.get(alias.lower())
            if original and original not in found:
                found.append(original)
        return found

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Map `df` columns to the standard feature schema and return a clean DataFrame.

        Parameters
        ----------
        df : pd.DataFrame
            Raw CSV data (any column naming convention).

        Returns
        -------
        pd.DataFrame
            Exactly the 6 standard columns, fully numeric, non-negative.
        """
        if not isinstance(df, pd.DataFrame):
            raise ValueError("Input must be a pandas DataFrame.")
        if df.empty:
            raise ValueError("Input DataFrame is empty.")

        df = df.copy()
        df.columns = df.columns.str.strip()       # strip leading/trailing spaces
        result = pd.DataFrame(index=df.index)

        for feature in STANDARD_FEATURES:
            matches = self._find_columns(df, feature)
            if matches:
                if feature in ('src_port', 'dst_port', 'protocol'):
                    result[feature] = df[matches[0]]
                else:
                    # Sum multiple matching columns (e.g. Fwd + Bwd packet counts)
                    result[feature] = df[matches].apply(pd.to_numeric, errors='coerce').sum(axis=1)
                logger.debug(f"[DataCleaner] '{feature}' ← {matches}")
            else:
                result[feature] = 0.0
                logger.warning(f"[DataCleaner] '{feature}' not found – defaulting to 0.0")

        # Protocol normalisation
        result['protocol'] = result['protocol'].apply(normalize_protocol)

        # Fill NaN and clip negatives
        result.fillna(0, inplace=True)
        for col in STANDARD_FEATURES:
            result[col] = pd.to_numeric(result[col], errors='coerce').fillna(0).clip(lower=0)

        return result[STANDARD_FEATURES]


# ── Convenience wrapper ──────────────────────────────────────────────────────

def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Module-level shortcut for DataCleaner().clean(df)."""
    return DataCleaner().clean(df)


def preprocess_batch(rows: list) -> list:
    """
    Accept a list of feature dicts or lists and return a normalised list of
    6-element float lists ready for model inference.
    """
    records = []
    for row in rows:
        if isinstance(row, dict):
            record = [float(row.get(f, 0)) for f in STANDARD_FEATURES]
        else:
            record = [float(v) for v in row]
        records.append(record)
    return records
