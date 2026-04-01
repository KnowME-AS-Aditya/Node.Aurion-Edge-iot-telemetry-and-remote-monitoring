"""
ML Service for Node.Aurion backend.
Loads and runs trained ML models for anomaly detection and power prediction.
"""
import os
import pickle
import joblib
import numpy as np
from typing import Dict, Optional
from pathlib import Path
from app.core.config import settings
from app.core.logging import logger

class MLService:
    """ML inference service for telemetry data"""
    
    def __init__(self):
        self.models_dir = Path(settings.ML_MODEL_PATH)
        self.anomaly_model = None
        self.prediction_model = None
        self.model_version = "v1.0"
        self.anomaly_threshold = 0.7
        
        # Load models if available
        self._load_models()
        
    def _load_models(self):
        """Load trained ML models from disk"""
        try:
            # Try to load anomaly detection model
            # Note: Looking for 'anamoly_model.pkl' (typo in filename) until ML team fixes it
            anomaly_paths = [
                self.models_dir / "anamoly_model.pkl",  # Current filename (typo)
                self.models_dir / "anomaly_model.pkl",  # Correct spelling (fallback)
                self.models_dir / "anomaly_model.joblib",
                self.models_dir / "anomaly_model.h5"
            ]
            
            for path in anomaly_paths:
                if path.exists():
                    logger.info(f"📦 Loading anomaly model from {path}")
                    if path.suffix == ".pkl":
                        with open(path, 'rb') as f:
                            self.anomaly_model = pickle.load(f)
                    elif path.suffix == ".joblib":
                        self.anomaly_model = joblib.load(path)
                    logger.info(f"✅ Anomaly model loaded: {type(self.anomaly_model).__name__}")
                    break
            
            # Try to load prediction model
            prediction_paths = [
                self.models_dir / "power_prediction_model.pkl",
                self.models_dir / "prediction_model.pkl",
                self.models_dir / "power_model.joblib"
            ]
            
            for path in prediction_paths:
                if path.exists():
                    logger.info(f"📦 Loading prediction model from {path}")
                    if path.suffix == ".pkl":
                        with open(path, 'rb') as f:
                            self.prediction_model = pickle.load(f)
                    elif path.suffix == ".joblib":
                        self.prediction_model = joblib.load(path)
                    logger.info(f"✅ Prediction model loaded: {type(self.prediction_model).__name__}")
                    break
            
            # Set model version based on what's loaded
            if self.anomaly_model and self.prediction_model:
                self.model_version = "production-v1.0"
                logger.info("🤖 ML Service initialized with REAL models")
            elif self.anomaly_model or self.prediction_model:
                self.model_version = "hybrid-v1.0"
                logger.warning("⚠️ ML Service partially loaded (some models missing)")
            else:
                self.model_version = "stub-v1.0"
                logger.warning("⚠️ No ML models found - using stub predictions")
                
        except Exception as e:
            logger.error(f"❌ Error loading ML models: {e}")
            self.model_version = "stub-v1.0"
    
    def predict(self, telemetry_data: dict) -> Dict:
        """
        Run ML inference on telemetry data.
        
        Args:
            telemetry_data: Raw telemetry payload from MQTT
            
        Returns:
            Dictionary with predictions and anomaly scores
        """
        try:
            # Extract features from telemetry
            power = telemetry_data.get("sensors", {}).get("power", {})
            environment = telemetry_data.get("sensors", {}).get("environment", {})
            
            voltage = power.get("voltage", 0.0)
            current = power.get("current", 0.0)
            temperature = environment.get("temperature", 25.0)
            humidity = environment.get("humidity", 50.0)
            battery_soc = power.get("battery_soc", 50.0)
            
            # Run predictions
            predicted_power = self._predict_power(voltage, current, temperature)
            predicted_voltage = self._predict_voltage(voltage, temperature, battery_soc)
            anomaly_score = self._detect_anomaly(voltage, current, temperature, humidity)
            
            is_anomaly = anomaly_score > self.anomaly_threshold
            
            result = {
                "timestamp": telemetry_data.get("timestamp"),
                "device_id": telemetry_data.get("device_id"),
                "predicted_power": predicted_power,
                "predicted_voltage": predicted_voltage,
                "anomaly_score": anomaly_score,
                "is_anomaly": is_anomaly,
                "model_version": self.model_version
            }
            
            if is_anomaly:
                logger.warning(f"⚠️ Anomaly detected! Score: {anomaly_score:.3f}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ ML prediction error: {e}")
            return self._get_default_prediction(telemetry_data)
    
    def _predict_power(self, voltage: float, current: float, temperature: float) -> float:
        """
        Predict next power value using trained model or fallback.
        """
        if self.prediction_model is not None:
            try:
                # Prepare features for model (adjust based on your model's input)
                features = np.array([[voltage, current, temperature]])
                prediction = self.prediction_model.predict(features)[0]
                return round(float(prediction), 2)
            except Exception as e:
                logger.error(f"Prediction model error: {e}")
        
        # Fallback: Simple calculation
        import random
        base_prediction = voltage * current
        noise = random.uniform(-0.2, 0.2)
        return round(base_prediction + noise, 2)
    
    def _predict_voltage(self, voltage: float, temperature: float, battery_soc: float) -> float:
        """
        Predict next voltage value.
        """
        # If you have a separate voltage prediction model, use it here
        # For now, use simple heuristic
        import random
        temp_factor = (temperature - 25) * 0.01
        battery_factor = (battery_soc - 50) * 0.001
        noise = random.uniform(-0.05, 0.05)
        return round(voltage + temp_factor + battery_factor + noise, 2)
    
    def _detect_anomaly(self, voltage: float, current: float, 
                       temperature: float, humidity: float) -> float:
        """
        Detect anomalies using trained model or fallback rules.
        """
        if self.anomaly_model is not None:
            try:
                # Prepare features for anomaly model
                features = np.array([[voltage, current, temperature, humidity]])
                
                # Different models have different methods
                if hasattr(self.anomaly_model, 'decision_function'):
                    # Isolation Forest, One-Class SVM
                    score = self.anomaly_model.decision_function(features)[0]
                    # Normalize to 0-1 range (lower score = more anomalous)
                    anomaly_score = 1.0 / (1.0 + np.exp(score))
                elif hasattr(self.anomaly_model, 'score_samples'):
                    # Isolation Forest alternative
                    score = self.anomaly_model.score_samples(features)[0]
                    anomaly_score = 1.0 / (1.0 + np.exp(score))
                elif hasattr(self.anomaly_model, 'predict_proba'):
                    # Classifier-based anomaly detection
                    proba = self.anomaly_model.predict_proba(features)[0]
                    anomaly_score = 1.0 - proba[0]  # Assuming class 0 is normal
                else:
                    # Generic predict
                    prediction = self.anomaly_model.predict(features)[0]
                    anomaly_score = float(prediction)
                
                return round(float(anomaly_score), 3)
                
            except Exception as e:
                logger.error(f"Anomaly model error: {e}")
        
        # Fallback: Rule-based detection (Solar Panel Specifications)
        import random
        anomaly_score = 0.0
        
        # Solar panel voltage range (normal: 10.5-15.0V)
        if voltage < 10.5:
            anomaly_score += 0.4  # Low voltage - critical
        elif voltage > 15.0:
            anomaly_score += 0.5  # Over voltage - very critical
        
        # Current range (normal: 0.3-2.0A for solar)
        if current < 0.2 or current > 2.5:
            anomaly_score += 0.3
        
        # Temperature range (normal: -10 to 65°C for solar panels)
        if temperature < -10:
            anomaly_score += 0.3  # Freezing
        elif temperature > 65:
            anomaly_score += 0.4  # Overheating
        
        # Add small random noise for uncertainty
        anomaly_score += random.uniform(0, 0.1)
        
        return round(min(anomaly_score, 1.0), 3)
    
    def _get_default_prediction(self, telemetry_data: dict) -> Dict:
        """Return safe default prediction on error"""
        return {
            "timestamp": telemetry_data.get("timestamp"),
            "device_id": telemetry_data.get("device_id"),
            "predicted_power": 0.0,
            "predicted_voltage": 0.0,
            "anomaly_score": 0.0,
            "is_anomaly": False,
            "model_version": f"{self.model_version}-fallback"
        }

# Global ML service instance
ml_service = MLService()
