# ML Models Directory

Place your trained ML models here.

## Expected Files

1. **Anomaly Detection Model**
   - Filename: `anomaly_model.pkl` (or `.h5`, `.joblib`, etc.)
   - Purpose: Detect anomalies in sensor readings
   - Input: Voltage, current, temperature
   - Output: Anomaly score (0.0 - 1.0)

2. **Power Prediction Model**
   - Filename: `power_prediction_model.pkl` (or `.h5`, `.joblib`, etc.)
   - Purpose: Predict future power consumption
   - Input: Historical voltage, current, temperature
   - Output: Predicted power (watts)

## Supported Formats

- `.pkl` - Scikit-learn models (pickle)
- `.joblib` - Scikit-learn models (joblib)
- `.h5` - Keras/TensorFlow models
- `.pt` - PyTorch models
- `.onnx` - ONNX models

## Current Structure

```
backend/
  └── models/
      ├── README.md (this file)
      ├── anomaly_model.pkl          ← Place your anomaly model here
      └── power_prediction_model.pkl ← Place your prediction model here
```

## Model Metadata

Document your models here:

### Anomaly Model
- **Type**: [e.g., Isolation Forest, Autoencoder]
- **Framework**: [e.g., scikit-learn, TensorFlow]
- **Version**: [e.g., v1.0]
- **Training Date**: [YYYY-MM-DD]
- **Accuracy**: [e.g., 95%]

### Prediction Model
- **Type**: [e.g., LSTM, Random Forest]
- **Framework**: [e.g., scikit-learn, TensorFlow]
- **Version**: [e.g., v1.0]
- **Training Date**: [YYYY-MM-DD]
- **MAE/RMSE**: [metrics]
