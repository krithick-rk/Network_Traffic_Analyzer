"""
CIC-IDS 2017 Model Training Pipeline
=====================================

This module provides a complete training pipeline for building both classification
and anomaly detection models for network intrusion detection systems.

Trains:
1. RandomForestClassifier for multi-class attack classification
2. IsolationForest for anomaly detection on normal traffic baseline

Author: ML Engineering
Version: 1.0
"""

import os
import logging
from pathlib import Path
from typing import Tuple, Dict, Any, Optional

import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import (
    accuracy_score, 
    classification_report, 
    confusion_matrix, 
    roc_auc_score
)
import warnings

warnings.filterwarnings('ignore')


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# SCRIPT_DIR is backend/utils, so BASE_DIR is backend/
BASE_DIR = Path(__file__).resolve().parent.parent


class ModelTrainer:
    """
    Comprehensive model trainer for network intrusion detection.
    
    Trains and evaluates:
    - RandomForestClassifier for multi-class classification
    - IsolationForest for anomaly detection
    """
    
    # Model hyperparameters
    RF_PARAMS = {
        'n_estimators': 100,
        'max_depth': 20,
        'min_samples_split': 10,
        'min_samples_leaf': 4,
        'n_jobs': -1,
        'random_state': 42,
        'verbose': 1
    }
    
    IF_PARAMS = {
        'n_estimators': 100,
        'contamination': 0.05,
        'random_state': 42,
        'n_jobs': -1
    }
    
    # Anomaly detection thresholds
    ANOMALY_THRESHOLD = -0.5
    
    def __init__(
        self,
        data_dir: str | None = None,
        model_output_dir: str | None = None,
        random_state: int = 42
    ):
        """
        Initialize the model trainer.
        
        Args:
            data_dir: Directory containing preprocessed data files
            model_output_dir: Directory to save trained models
            random_state: Random seed for reproducibility
        """
        self.data_dir = Path(data_dir).resolve() if data_dir else (BASE_DIR / 'data' / 'output')
        self.model_output_dir = Path(model_output_dir).resolve() if model_output_dir else (BASE_DIR / 'models')
        self.model_output_dir.mkdir(parents=True, exist_ok=True)
        self.random_state = random_state
        
        # Model components
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.scaler = None
        self.label_encoder = None
        
        # Trained models
        self.rf_model = None
        self.anomaly_model = None
        
        logger.info(f"ModelTrainer initialized with data_dir={data_dir}")
    
    def load_data(self) -> None:
        """Load preprocessed data and artifacts from disk."""
        logger.info("Loading preprocessed data...")
        
        # Load data splits
        data_split_path = self.data_dir / 'data_split.pkl'
        if not data_split_path.exists():
            raise FileNotFoundError(f"Data split file not found: {data_split_path}")
        
        data_splits = joblib.load(data_split_path)
        self.X_train = data_splits['X_train']
        self.X_test = data_splits['X_test']
        self.y_train = data_splits['y_train']
        self.y_test = data_splits['y_test']
        logger.info(f"Loaded data splits - X_train: {self.X_train.shape}, X_test: {self.X_test.shape}")
        
        # Load scaler
        scaler_path = self.data_dir / 'scaler.pkl'
        if scaler_path.exists():
            self.scaler = joblib.load(scaler_path)
            logger.info("Loaded scaler artifact")
        
        # Load label encoder
        encoder_path = self.data_dir / 'label_encoder.pkl'
        if not encoder_path.exists():
            raise FileNotFoundError(f"Label encoder file not found: {encoder_path}")
        
        self.label_encoder = joblib.load(encoder_path)
        logger.info(f"Loaded label encoder with classes: {list(self.label_encoder.classes_)}")
    
    def train_classification_model(self) -> RandomForestClassifier:
        """
        Train a Random Forest classifier for multi-class attack classification.
        
        Returns:
            Trained RandomForestClassifier model
        """
        logger.info("Training RandomForestClassifier...")
        logger.info(f"Training samples: {len(self.X_train)}")
        logger.info(f"Model hyperparameters: {self.RF_PARAMS}")
        
        self.rf_model = RandomForestClassifier(**self.RF_PARAMS)
        self.rf_model.fit(self.X_train, self.y_train)
        
        logger.info("RandomForestClassifier training completed")
        
        return self.rf_model
    
    def evaluate_classification_model(self) -> Dict[str, Any]:
        """
        Evaluate the classification model on test set.
        
        Returns:
            Dictionary containing evaluation metrics
        """
        logger.info("Evaluating classification model...")
        
        # Make predictions
        y_pred = self.rf_model.predict(self.X_test)
        y_pred_proba = self.rf_model.predict_proba(self.X_test)
        
        # Calculate metrics
        accuracy = accuracy_score(self.y_test, y_pred)
        logger.info(f"Model Accuracy: {accuracy:.4f}")
        
        # Multi-class ROC-AUC (One-vs-Rest)
        try:
            roc_auc = roc_auc_score(
                self.y_test,
                y_pred_proba,
                multi_class='ovr',
                average='weighted'
            )
            logger.info(f"Weighted ROC-AUC: {roc_auc:.4f}")
        except Exception as e:
            logger.warning(f"Could not calculate ROC-AUC: {e}")
            roc_auc = None
        
        # Confusion matrix
        cm = confusion_matrix(self.y_test, y_pred)
        logger.info(f"Confusion Matrix shape: {cm.shape}")
        
        # Classification report
        class_names = self.label_encoder.classes_
        class_report = classification_report(
            self.y_test,
            y_pred,
            target_names=class_names,
            zero_division=0
        )
        
        metrics = {
            'accuracy': accuracy,
            'roc_auc': roc_auc,
            'confusion_matrix': cm,
            'classification_report': class_report,
            'y_pred': y_pred,
            'y_pred_proba': y_pred_proba
        }
        
        return metrics
    
    def train_anomaly_model(self) -> IsolationForest:
        """
        Train an Isolation Forest model for anomaly detection.
        
        Uses only samples from the 'normal' class to establish a baseline.
        
        Returns:
            Trained IsolationForest model
        """
        logger.info("Training IsolationForest for anomaly detection...")
        
        # Get the label encoding for 'normal' class
        normal_label = np.where(self.label_encoder.classes_ == 'normal')[0]
        if len(normal_label) == 0:
            raise ValueError("'normal' class not found in label encoder")
        
        normal_label_encoded = normal_label[0]
        logger.info(f"'normal' class encoded as: {normal_label_encoded}")
        
        # Convert to numpy arrays to avoid indexing issues
        y_train_array = np.asarray(self.y_train).flatten()
        X_train_array = np.asarray(self.X_train)
        
        # Filter training data to only normal samples
        normal_mask = y_train_array == normal_label_encoded
        X_train_normal = X_train_array[normal_mask]
        
        normal_count = len(X_train_normal)
        total_count = len(self.X_train)
        normal_percentage = (normal_count / total_count) * 100
        
        logger.info(f"Normal samples in training data: {normal_count:,} ({normal_percentage:.2f}%)")
        logger.info(f"Training IsolationForest on normal traffic baseline...")
        logger.info(f"Anomaly model hyperparameters: {self.IF_PARAMS}")
        
        self.anomaly_model = IsolationForest(**self.IF_PARAMS)
        self.anomaly_model.fit(X_train_normal)
        
        logger.info("IsolationForest training completed")
        
        return self.anomaly_model
    
    def evaluate_anomaly_model(self) -> Dict[str, Any]:
        """
        Evaluate the anomaly detection model.
        
        Returns:
            Dictionary containing anomaly detection metrics
        """
        logger.info("Evaluating anomaly model on test set...")
        
        # Get normal label encoding
        normal_label = np.where(self.label_encoder.classes_ == 'normal')[0][0]
        
        # Convert to numpy arrays
        y_test_array = np.asarray(self.y_test).flatten()
        X_test_array = np.asarray(self.X_test)
        
        normal_mask_test = y_test_array == normal_label
        
        # Get anomaly scores
        anomaly_scores = self.anomaly_model.score_samples(X_test_array)
        predictions = self.anomaly_model.predict(X_test_array)
        
        # Predictions: -1 = anomaly, 1 = normal (from IsolationForest)
        # Convert to binary: 1 = normal, 0 = anomaly
        binary_predictions = (predictions == 1).astype(int)
        binary_truth = normal_mask_test.astype(int)
        
        # Calculate metrics
        anomaly_detection_accuracy = accuracy_score(binary_truth, binary_predictions)
        
        logger.info(f"Anomaly Detection Accuracy: {anomaly_detection_accuracy:.4f}")
        logger.info(f"Anomaly samples detected: {np.sum(predictions == -1):,}")
        logger.info(f"Normal samples detected: {np.sum(predictions == 1):,}")
        
        metrics = {
            'accuracy': anomaly_detection_accuracy,
            'anomaly_scores': anomaly_scores,
            'predictions': predictions,
            'anomaly_count': np.sum(predictions == -1),
            'normal_count': np.sum(predictions == 1)
        }
        
        return metrics
    
    def save_models(self) -> None:
        """Save trained models to disk using joblib."""
        logger.info("Saving trained models...")
        
        # Save classification model
        rf_path = self.model_output_dir / 'classifier.pkl'
        joblib.dump(self.rf_model, rf_path)
        logger.info(f"Saved classification model to {rf_path}")
        
        # Save anomaly detection model
        anomaly_path = self.model_output_dir / 'anomaly.pkl'
        joblib.dump(self.anomaly_model, anomaly_path)
        logger.info(f"Saved anomaly model to {anomaly_path}")
    
    def predict_attack(self, sample: np.ndarray) -> Dict[str, Any]:
        """
        Predict attack type for a given sample.
        
        Args:
            sample: Input feature vector (should be normalized)
            
        Returns:
            Dictionary containing prediction label, probability, and confidence
        """
        if self.rf_model is None:
            raise ValueError("Classification model not trained. Call train_classification_model() first.")
        
        # Convert to numpy array and ensure 2D
        sample = np.asarray(sample)
        if sample.ndim == 1:
            sample = sample.reshape(1, -1)
        
        # Make prediction
        prediction_encoded = self.rf_model.predict(sample)[0]
        probabilities = self.rf_model.predict_proba(sample)[0]
        confidence = np.max(probabilities)
        
        # Decode label
        prediction_label = self.label_encoder.inverse_transform([prediction_encoded])[0]
        
        return {
            'predicted_attack': prediction_label,
            'confidence': confidence,
            'prediction_encoded': prediction_encoded,
            'all_probabilities': probabilities
        }
    
    def detect_anomaly(self, sample: np.ndarray) -> Dict[str, Any]:
        """
        Detect if a sample is anomalous.
        
        Args:
            sample: Input feature vector (should be normalized)
            
        Returns:
            Dictionary containing anomaly score and boolean flag
        """
        if self.anomaly_model is None:
            raise ValueError("Anomaly model not trained. Call train_anomaly_model() first.")
        
        # Convert to numpy array and ensure 2D
        sample = np.asarray(sample)
        if sample.ndim == 1:
            sample = sample.reshape(1, -1)
        
        # Get anomaly score and prediction
        anomaly_score = self.anomaly_model.score_samples(sample)[0]
        prediction = self.anomaly_model.predict(sample)[0]
        
        # -1 means anomaly, 1 means normal
        is_anomaly = prediction == -1
        
        return {
            'anomaly_score': anomaly_score,
            'is_anomaly': is_anomaly,
            'threshold': self.ANOMALY_THRESHOLD,
            'prediction': prediction
        }
    
    def print_feature_importance(self, top_n: int = 10) -> None:
        """
        Print the most important features from the random forest model.
        
        Args:
            top_n: Number of top features to display
        """
        if self.rf_model is None:
            logger.warning("Classification model not available")
            return
        
        importances = self.rf_model.feature_importances_
        feature_names = self.X_train.columns if hasattr(self.X_train, 'columns') else [f"Feature_{i}" for i in range(len(importances))]
        
        # Get top features
        top_indices = np.argsort(importances)[-top_n:][::-1]
        
        print(f"\nTop {top_n} Important Features:")
        print("-" * 50)
        for rank, idx in enumerate(top_indices, 1):
            print(f"{rank:2d}. {feature_names[idx]:20s}: {importances[idx]:.4f}")
    
    def run(self) -> Dict[str, Any]:
        """
        Execute the complete model training pipeline.
        
        Returns:
            Dictionary containing all training results and models
        """
        try:
            logger.info("Starting model training pipeline...")
            
            # Step 1: Load data
            self.load_data()
            
            # Step 2: Train classification model
            self.train_classification_model()
            
            # Step 3: Evaluate classification model
            clf_metrics = self.evaluate_classification_model()
            
            # Step 4: Train anomaly model
            self.train_anomaly_model()
            
            # Step 5: Evaluate anomaly model
            anomaly_metrics = self.evaluate_anomaly_model()
            
            # Step 6: Save models
            self.save_models()
            
            logger.info("Model training pipeline completed successfully!")
            
            return {
                'rf_model': self.rf_model,
                'anomaly_model': self.anomaly_model,
                'classification_metrics': clf_metrics,
                'anomaly_metrics': anomaly_metrics,
                'label_encoder': self.label_encoder,
                'models_dir': self.model_output_dir
            }
        
        except Exception as e:
            logger.error(f"Pipeline failed with error: {e}")
            raise


def print_summary_report(results: Dict[str, Any], label_encoder) -> None:
    """
    Print a comprehensive summary report of training results.
    
    Args:
        results: Dictionary containing all training results
        label_encoder: LabelEncoder for decoding class labels
    """
    print("\n" + "=" * 70)
    print("MODEL TRAINING SUMMARY REPORT")
    print("=" * 70)
    
    # Classification model metrics
    print("\n[1] CLASSIFICATION MODEL")
    print("-" * 70)
    clf_metrics = results['classification_metrics']
    print(f"Accuracy Score: {clf_metrics['accuracy']:.4f}")
    if clf_metrics['roc_auc']:
        print(f"Weighted ROC-AUC: {clf_metrics['roc_auc']:.4f}")
    
    print("\nConfusion Matrix Shape:", clf_metrics['confusion_matrix'].shape)
    print("(Rows=True Labels, Cols=Predictions)")
    
    print("\nClassification Report:")
    print(clf_metrics['classification_report'])
    
    # Anomaly model metrics
    print("\n[2] ANOMALY DETECTION MODEL")
    print("-" * 70)
    anomaly_metrics = results['anomaly_metrics']
    print(f"Anomaly Detection Accuracy: {anomaly_metrics['accuracy']:.4f}")
    print(f"Normal Samples Detected: {anomaly_metrics['normal_count']:,}")
    print(f"Anomalous Samples Detected: {anomaly_metrics['anomaly_count']:,}")
    
    # Models saved
    print("\n[3] MODEL ARTIFACTS")
    print("-" * 70)
    models_dir = results['models_dir']
    print(f"Models saved to: {models_dir}")
    print(f"  - Classification Model: classifier.pkl")
    print(f"  - Anomaly Detection Model: anomaly.pkl")
    
    # Classes
    print("\n[4] SUPPORTED ATTACK CLASSES")
    print("-" * 70)
    classes = label_encoder.classes_
    print(f"Total classes: {len(classes)}")
    for i, cls in enumerate(classes, 1):
        print(f"  {i:2d}. {cls}")
    
    print("\n" + "=" * 70)


def main():
    """Main entry point for model training."""
    try:
        # Initialize trainer
        trainer = ModelTrainer(
            data_dir=str(BASE_DIR / 'data' / 'output'),
            model_output_dir=str(BASE_DIR / 'models')
        )
        
        # Run training pipeline
        results = trainer.run()
        
        # Print summary report
        print_summary_report(results, trainer.label_encoder)
        
        # Print feature importance
        trainer.print_feature_importance(top_n=10)
        
        print("\n[SUCCESS] Model training completed successfully!")
        print(f"[SUCCESS] Models saved to: {results['models_dir']}")
        
        # Example usage of helper functions
        print("\n" + "=" * 70)
        print("EXAMPLE: Helper Functions Usage")
        print("=" * 70)
        
        # Get a sample from test set
        sample = trainer.X_test.iloc[0].values
        
        # Predict attack
        prediction = trainer.predict_attack(sample)
        print(f"\nPrediction Result:")
        print(f"  Predicted Attack: {prediction['predicted_attack']}")
        print(f"  Confidence: {prediction['confidence']:.4f}")
        
        # Detect anomaly
        anomaly = trainer.detect_anomaly(sample)
        print(f"\nAnomaly Detection Result:")
        print(f"  Anomaly Score: {anomaly['anomaly_score']:.4f}")
        print(f"  Is Anomaly: {anomaly['is_anomaly']}")
        print(f"  Threshold: {anomaly['threshold']}")
        
        print("\n" + "=" * 70)
    
    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        print(f"\n[ERROR] {e}")
        exit(1)
    except ValueError as e:
        logger.error(f"Value error: {e}")
        print(f"\n[ERROR] {e}")
        exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"\n[ERROR] Unexpected error: {e}")
        exit(1)


if __name__ == '__main__':
    main()
