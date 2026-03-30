import os
import logging
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score, precision_score, recall_score
from sklearn.preprocessing import StandardScaler, LabelEncoder

from utils.data_cleaner import DataCleaner, preprocess_batch
from utils.schema import STANDARD_FEATURES

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'data'
MODELS_DIR = BASE_DIR / 'models'
OUTPUT_DIR = DATA_DIR / 'output'

def ensure_dirs():
    """Create necessary directories if they don't exist."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def train_network_intrusion_system(dataset_path: str, dataset_type: str = 'CIC-IDS-2017'):
    """Full training pipeline for classification and anomaly detection."""
    
    ensure_dirs()
    
    # 1. Load Dataset
    logger.info(f"Loading dataset from: {dataset_path} (Type: {dataset_type})")
    df = pd.read_csv(dataset_path, low_memory=False)
    
    # 2. Clean and Map to Standard Features
    logger.info("Cleaning data and mapping to standard schema...")
    cleaner = DataCleaner(dataset_type)
    cleaned_df = cleaner.clean(df)
    
    if 'Label' not in cleaned_df.columns:
        raise ValueError("Dataset must contain a label column for training.")
        
    X = cleaned_df[STANDARD_FEATURES]
    y = cleaned_df['Label']
    
    # 3. Encoding and Scaling
    logger.info("Fitting encoders and scalers...")
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # 4. Train-Test Split
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded)
    
    # 5. Train Classification Model (RandomForest)
    logger.info("Training RandomForestClassifier...")
    clf = RandomForestClassifier(n_estimators=100, max_depth=15, n_jobs=-1, random_state=42)
    clf.fit(X_train, y_train)
    
    # Evaluation
    y_pred = clf.predict(X_test)
    logger.info("\nClassification Report:\n" + classification_report(y_test, y_pred, target_names=le.classes_))
    logger.info(f"Accuracy: {accuracy_score(y_test, y_pred):.4f}")
    
    # 6. Train Anomaly Detection Model (IsolationForest)
    # Important: Isolation Forest is trained ONLY on NORMAL traffic
    logger.info("Training IsolationForest on normal traffic...")
    normal_idx = (y_train == le.transform(['normal'])[0])
    X_normal = X_train[normal_idx]
    
    if len(X_normal) == 0:
        logger.warning("No 'normal' traffic found for anomaly training! Using full dataset instead.")
        X_normal = X_train
        
    iso = IsolationForest(contamination=0.01, n_estimators=100, random_state=42, n_jobs=-1)
    iso.fit(X_normal)
    
    # 7. Save Artifacts
    logger.info(f"Saving artifacts to {MODELS_DIR} and {OUTPUT_DIR}...")
    joblib.dump(clf, MODELS_DIR / 'classifier.pkl')
    joblib.dump(iso, MODELS_DIR / 'anomaly.pkl')
    joblib.dump(scaler, OUTPUT_DIR / 'scaler.pkl')
    joblib.dump(le, OUTPUT_DIR / 'label_encoder.pkl')
    
    logger.info("Training complete!")

if __name__ == "__main__":
    # Example usage: Find the first CSV in backend/data/
    csv_files = list(DATA_DIR.glob('*.csv')) + list(DATA_DIR.glob('**/*.csv'))
    if not csv_files:
        logger.error(f"No CSV files found in {DATA_DIR}. Please place a dataset there.")
    else:
        target_csv = str(csv_files[0])
        # Detect dataset type from filename if needed, or default
        dtype = 'CIC-IDS-2017'
        if 'unsw' in target_csv.lower(): dtype = 'UNSW-NB15'
        elif 'kdd' in target_csv.lower(): dtype = 'NSL-KDD'
        
        train_network_intrusion_system(target_csv, dataset_type=dtype)
