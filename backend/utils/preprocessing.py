"""
CIC-IDS 2017 Dataset Preprocessing Pipeline
============================================

Production-ready preprocessing pipeline for the CIC-IDS 2017 dataset.
Automatically discovers all CSV files in or below the script's directory.

Run from the project root (Data Set/):
    python preprocessing.py

Outputs saved to: output/
    - scaler.pkl
    - label_encoder.pkl
    - data_split.pkl
"""

import os
import glob
import logging
import sys
from pathlib import Path
from typing import Tuple, Dict, Any

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
import joblib


# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('preprocessing.log', mode='w', encoding='utf-8'),
    ]
)
logger = logging.getLogger(__name__)

# ── Script directory (always correct regardless of CWD) ──────────────────────
SCRIPT_DIR = Path(__file__).resolve().parent


class DatasetPreprocessor:
    """
    Comprehensive preprocessor for the CIC-IDS 2017 dataset.

    Handles:
    - Dynamic CSV discovery (searches SCRIPT_DIR and all sub-folders)
    - Data cleaning and validation
    - Feature engineering
    - Label processing and encoding
    - Feature normalization
    - Train-test splitting
    - Artifact persistence
    """

    # Columns to drop during cleaning (not always present – dropped if found)
    DROP_COLUMNS = ['Flow ID', 'Source IP', 'Destination IP', 'Timestamp']

    # Final feature set used by the model (DO NOT CHANGE – must match main.py)
    FINAL_FEATURES = ['duration', 'packet_count', 'byte_count', 'src_port', 'dst_port', 'protocol']

    TEST_SIZE    = 0.2
    RANDOM_STATE = 42

    def __init__(
        self,
        dataset_dir: str | None = None,
        output_dir:  str        = 'output/',
    ):
        """
        Args:
            dataset_dir: Root directory to search for CSV files.
                         Defaults to the directory containing this script.
            output_dir:  Relative (to CWD) or absolute path for output files.
        """
        self.dataset_dir = Path(dataset_dir).resolve() if dataset_dir else SCRIPT_DIR
        self.output_dir  = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.df            = None
        self.scaler        = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.X_train = self.X_test = self.y_train = self.y_test = None

        logger.info(f"Preprocessor initialised")
        logger.info(f"  dataset_dir : {self.dataset_dir}")
        logger.info(f"  output_dir  : {self.output_dir.resolve()}")

    # ── 1. Load ───────────────────────────────────────────────────────────────

    def load_and_merge_csv(self) -> pd.DataFrame:
        """
        Discover all *.csv files under dataset_dir (recursive) and merge them.

        Search order:
          1. <dataset_dir>/**/*.csv   (recursive)
          2. Current working directory *.csv  (fallback)

        Raises:
            FileNotFoundError: No CSV files found anywhere.
            ValueError:        CSV files have incompatible columns.
        """
        logger.info(f"Searching for CSV files under: {self.dataset_dir}")

        csv_files = sorted(
            glob.glob(str(self.dataset_dir / '**' / '*.csv'), recursive=True)
        )

        # Fallback: current working directory (flat)
        if not csv_files:
            logger.warning(
                f"No CSV files found under {self.dataset_dir}. "
                "Falling back to current working directory…"
            )
            csv_files = sorted(glob.glob('*.csv'))

        if not csv_files:
            raise FileNotFoundError(
                f"No CSV files found. Please place the CIC-IDS 2017 CSV files "
                f"in or below: {self.dataset_dir}"
            )

        logger.info(f"Found {len(csv_files)} CSV file(s):")
        for f in csv_files:
            logger.info(f"  {f}")

        dataframes = []
        for file_path in csv_files:
            try:
                logger.info(f"Loading {Path(file_path).name} …")
                df = pd.read_csv(file_path, low_memory=False)
                dataframes.append(df)
                logger.info(f"  → shape: {df.shape}")
            except Exception as exc:
                logger.error(f"Failed to load {file_path}: {exc}")
                raise

        self.df = pd.concat(dataframes, ignore_index=True)
        logger.info(f"Merged dataset shape: {self.df.shape}")
        return self.df

    # ── 2. Clean ──────────────────────────────────────────────────────────────

    def clean_dataset(self) -> pd.DataFrame:
        """Strip whitespace from column names, drop unused cols, remove NaN/Inf."""
        if self.df is None:
            raise ValueError("Dataset not loaded. Call load_and_merge_csv() first.")

        logger.info("Cleaning dataset …")

        # Strip leading/trailing whitespace from column names
        self.df.columns = self.df.columns.str.strip()
        logger.info("  Stripped whitespace from column names")

        # Drop optional metadata columns
        cols_to_drop = [c for c in self.DROP_COLUMNS if c in self.df.columns]
        if cols_to_drop:
            self.df.drop(columns=cols_to_drop, inplace=True)
            logger.info(f"  Dropped columns: {cols_to_drop}")

        # Replace Inf values
        self.df.replace([np.inf, -np.inf], np.nan, inplace=True)
        logger.info("  Replaced Inf values with NaN")

        # Drop rows with any NaN
        before = len(self.df)
        self.df.dropna(inplace=True)
        dropped = before - len(self.df)
        logger.info(f"  Dropped {dropped:,} rows containing NaN")

        # Validate: no NaN or Inf remain
        assert not self.df.isnull().any().any(), "NaN values remain after cleaning!"
        assert not np.isinf(self.df.select_dtypes(include=[np.number])).any().any(), \
            "Inf values remain after cleaning!"

        logger.info(f"Cleaned dataset shape: {self.df.shape}")
        return self.df

    # ── 3. Feature engineering ────────────────────────────────────────────────

    def _find_col(self, *keywords: str):
        """Return the first column whose name contains any keyword (case-insensitive)."""
        for kw in keywords:
            match = next(
                (c for c in self.df.columns if kw.lower() in c.lower()), None
            )
            if match:
                return match
        return None

    def engineer_features(self) -> pd.DataFrame:
        """Map raw CIC-IDS 2017 columns to the 6 model features."""
        logger.info("Engineering features …")

        # duration
        col = self._find_col('Flow Duration')
        if col:
            self.df['duration'] = self.df[col]
        else:
            logger.warning("  'Flow Duration' not found → using 0")
            self.df['duration'] = 0

        # packet_count = Fwd + Bwd packets
        fwd = self._find_col('Total Fwd Packets')
        bwd = self._find_col('Total Backward Packets')
        self.df['packet_count'] = (
            (self.df[fwd] if fwd else 0) + (self.df[bwd] if bwd else 0)
        )

        # byte_count = Fwd + Bwd bytes
        fb = self._find_col('Total Length of Fwd Packets', 'Fwd Packets Length Total')
        bb = self._find_col('Total Length of Bwd Packets', 'Bwd Packets Length Total')
        self.df['byte_count'] = (
            (self.df[fb] if fb else 0) + (self.df[bb] if bb else 0)
        )

        # src_port
        col = self._find_col('Source Port')
        if col:
            self.df['src_port'] = self.df[col]
        else:
            logger.warning("  'Source Port' not found → using 0")
            self.df['src_port'] = 0

        # dst_port
        col = self._find_col('Destination Port')
        if col:
            self.df['dst_port'] = self.df[col]
        else:
            logger.warning("  'Destination Port' not found → using 0")
            self.df['dst_port'] = 0

        # protocol
        col = self._find_col('Protocol')
        if col:
            self.df['protocol'] = self.df[col]
        else:
            # Fallback: Packet Length Mean as numerical substitute
            col = self._find_col('Packet Length Mean')
            if col:
                logger.warning("  'Protocol' not found → using 'Packet Length Mean'")
                self.df['protocol'] = self.df[col]
            else:
                logger.warning("  'Protocol' not found → using 0")
                self.df['protocol'] = 0

        # Ensure all engineered features are numeric and non-negative
        for feat in self.FINAL_FEATURES:
            self.df[feat] = pd.to_numeric(self.df[feat], errors='coerce').fillna(0)
            self.df[feat] = self.df[feat].clip(lower=0)

        logger.info(f"Feature engineering complete. Sample:\n{self.df[self.FINAL_FEATURES].head(3)}")
        return self.df

    # ── 4. Labels ─────────────────────────────────────────────────────────────

    def process_labels(self, label_column: str = 'Label') -> pd.DataFrame:
        """Normalise label strings: lowercase, underscore, benign→normal."""
        logger.info("Processing labels …")

        # Try to locate label column (whitespace-stripped names)
        if label_column not in self.df.columns:
            # Try case-insensitive search
            match = next(
                (c for c in self.df.columns if c.strip().lower() == label_column.lower()),
                None
            )
            if match:
                self.df.rename(columns={match: label_column}, inplace=True)
                logger.info(f"  Renamed '{match}' → '{label_column}'")
            else:
                raise ValueError(
                    f"Label column '{label_column}' not found. "
                    f"Available columns: {list(self.df.columns)}"
                )

        self.df[label_column] = (
            self.df[label_column]
            .astype(str)
            .str.strip()
            .str.lower()
            .str.replace(' ', '_', regex=False)
            .replace('benign', 'normal')
        )

        logger.info(f"  Unique labels: {sorted(self.df[label_column].unique())}")
        return self.df

    def encode_labels(self, label_column: str = 'Label') -> Tuple[pd.DataFrame, np.ndarray]:
        """Fit LabelEncoder and add encoded column."""
        logger.info("Encoding labels …")
        y_encoded = self.label_encoder.fit_transform(self.df[label_column])
        for i, lbl in enumerate(self.label_encoder.classes_):
            logger.info(f"  {i}: {lbl}")
        self.df['label_encoded'] = y_encoded
        return self.df, y_encoded

    # ── 5. Feature selection ──────────────────────────────────────────────────

    def select_features(self) -> Tuple[pd.DataFrame, pd.Series]:
        """Select the 6 model features and extract the encoded target."""
        logger.info(f"Selecting features: {self.FINAL_FEATURES}")
        missing = [f for f in self.FINAL_FEATURES if f not in self.df.columns]
        if missing:
            raise ValueError(f"Missing engineered features: {missing}")

        X = self.df[self.FINAL_FEATURES].copy()
        y = self.df['label_encoded'].copy()

        # Final NaN check after feature selection
        if X.isnull().any().any():
            logger.warning("NaN in feature matrix – filling with 0")
            X.fillna(0, inplace=True)

        logger.info(f"  X shape: {X.shape} | y shape: {y.shape}")
        return X, y

    # ── 6. Normalise ──────────────────────────────────────────────────────────

    def normalize_features(self, X: pd.DataFrame) -> pd.DataFrame:
        """Fit StandardScaler on X and return scaled DataFrame."""
        logger.info("Normalising features with StandardScaler …")
        X_scaled = self.scaler.fit_transform(X)
        return pd.DataFrame(X_scaled, columns=X.columns)

    # ── 7. Split ──────────────────────────────────────────────────────────────

    def split_data(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Stratified 80/20 train-test split."""
        logger.info(f"Splitting data (train={1-self.TEST_SIZE:.0%}, test={self.TEST_SIZE:.0%}) …")
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y,
            test_size=self.TEST_SIZE,
            random_state=self.RANDOM_STATE,
            stratify=y,
        )
        logger.info(f"  X_train: {self.X_train.shape} | X_test: {self.X_test.shape}")

    # ── 8. Save artifacts ─────────────────────────────────────────────────────

    def save_artifacts(self) -> None:
        """Persist scaler, label encoder, and data splits to output_dir."""
        logger.info(f"Saving artifacts to {self.output_dir.resolve()} …")

        joblib.dump(self.scaler,        self.output_dir / 'scaler.pkl')
        joblib.dump(self.label_encoder, self.output_dir / 'label_encoder.pkl')
        joblib.dump(
            {'X_train': self.X_train, 'X_test': self.X_test,
             'y_train': self.y_train, 'y_test':  self.y_test},
            self.output_dir / 'data_split.pkl'
        )

        logger.info("  ✓ scaler.pkl")
        logger.info("  ✓ label_encoder.pkl")
        logger.info("  ✓ data_split.pkl")

    # ── 9. Summary ────────────────────────────────────────────────────────────

    def print_summaries(self) -> None:
        print("\n" + "="*70)
        print("DATASET PREPROCESSING SUMMARY")
        print("="*70)
        print(f"\nDataset Shape : {self.df.shape}")
        print(f"  Samples     : {self.df.shape[0]:,}")
        print(f"  Columns     : {self.df.shape[1]}")

        print(f"\nFeature Preview (first 5 rows):")
        print(self.df[self.FINAL_FEATURES + ['label_encoded']].head())

        print(f"\nFeature Statistics:")
        print(self.df[self.FINAL_FEATURES].describe())

        print(f"\nClass Distribution (train set):")
        counts = pd.Series(self.y_train).value_counts()
        for code, cnt in counts.items():
            name = self.label_encoder.inverse_transform([code])[0]
            pct  = cnt / len(self.y_train) * 100
            print(f"  {name:30s}: {cnt:8,} ({pct:.2f}%)")

        print(f"\nSplit Info:")
        print(f"  Train : {len(self.X_train):,} ({len(self.X_train)/len(self.df)*100:.1f}%)")
        print(f"  Test  : {len(self.X_test):,}  ({len(self.X_test)/len(self.df)*100:.1f}%)")
        print("="*70)

    # ── 10. Full pipeline ─────────────────────────────────────────────────────

    def run(self, label_column: str = 'Label') -> Dict[str, Any]:
        """Execute the complete preprocessing pipeline end-to-end."""
        logger.info("="*60)
        logger.info("Starting preprocessing pipeline …")
        logger.info("="*60)
        try:
            self.load_and_merge_csv()
            self.clean_dataset()
            self.engineer_features()
            self.process_labels(label_column)
            self.encode_labels(label_column)
            X, y = self.select_features()
            X_norm = self.normalize_features(X)
            self.split_data(X_norm, y)
            self.save_artifacts()
            self.print_summaries()
            logger.info("Preprocessing pipeline completed successfully!")
            return {
                'X_train': self.X_train, 'X_test': self.X_test,
                'y_train': self.y_train, 'y_test':  self.y_test,
                'scaler': self.scaler, 'label_encoder': self.label_encoder,
                'output_dir': self.output_dir,
            }
        except Exception as exc:
            logger.error(f"Pipeline failed: {exc}", exc_info=True)
            raise


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    """Main entry point. Auto-detects CSV location (script directory)."""
    try:
        preprocessor = DatasetPreprocessor(
            dataset_dir=str(SCRIPT_DIR),  # CSVs sit next to this script
            output_dir='output/',         # relative to CWD (= script dir)
        )
        results = preprocessor.run(label_column='Label')
        print(f"\n[SUCCESS] Preprocessing complete. Artifacts → {results['output_dir'].resolve()}")
    except FileNotFoundError as exc:
        logger.error(str(exc))
        print(f"\n[ERROR] {exc}")
        sys.exit(1)
    except ValueError as exc:
        logger.error(str(exc))
        print(f"\n[ERROR] {exc}")
        sys.exit(1)
    except Exception as exc:
        logger.error(f"Unexpected error: {exc}", exc_info=True)
        print(f"\n[ERROR] Unexpected error: {exc}")
        sys.exit(1)


if __name__ == '__main__':
    main()
