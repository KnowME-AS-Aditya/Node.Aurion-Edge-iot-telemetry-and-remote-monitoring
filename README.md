<p align="center">
  <h1 align="center">⚡ Node.Aurion</h1>
  <p align="center"><strong>IoT Telemetry Pipeline — Edge Sensing · Cloud ML · Real-Time Dashboard</strong></p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-0.104-009688?logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/MQTT-HiveMQ-FF6600?logo=hivemq&logoColor=white" />
  <img src="https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikit-learn&logoColor=white" />
  <img src="https://img.shields.io/badge/database-SQLite-003B57?logo=sqlite&logoColor=white" />
</p>

---

## 📖 Overview

**Node.Aurion** is a complete IoT telemetry system designed for solar panel monitoring on edge devices (Raspberry Pi). It collects real-time sensor data, pipes it through an MQTT broker, runs ML-based anomaly detection and power prediction on a FastAPI backend, persists everything in SQLite, and streams enriched telemetry to a live web dashboard via WebSocket.

---

## 📸 Screenshots

### Live Dashboard — Real-Time Telemetry Streaming
![Live dashboard with real-time telemetry data, graphs, and ML predictions](docs/screenshots/live_dashboard.png)

### Swagger API Documentation
![Swagger API docs showing all REST endpoints](docs/screenshots/swagger_api_docs.png)

### Live Database Viewer
![Live database viewer showing record counts and latest entries](docs/screenshots/live_db_viewer.png)

### Anomaly Detection Highlighting
![Anomaly detection with highlighted alerts on dashboard](docs/screenshots/anomaly_detection.png)

### API Root Endpoint
![Root endpoint showing operational status](docs/screenshots/api_root_endpoint.png)

---

## 🏗️ System Architecture

```
┌─────────────────┐
│  Sensor Layer   │  Publishes RAW telemetry only
│  (Raspberry Pi) │  (voltage, current, temp, etc.)
└────────┬────────┘
         │ MQTT (HiveMQ Cloud)
         │ Topic: nodeaurion/telemetry/#
         ▼
┌─────────────────┐
│ FastAPI Backend  │  1. Receives raw telemetry
│   (Port 8000)   │  2. Stores in SQLite database
│                 │  3. Runs ML inference ⭐
│                 │  4. Adds predictions to packet
│                 │  5. Broadcasts enriched packet
└────────┬────────┘
         │ WebSocket
         │ ws://localhost:8000/ws/live
         ▼
┌─────────────────┐
│    Frontend     │  Receives ENRICHED telemetry
│  Dashboard      │  (raw data + predictions)
│  (Port 8080)    │
└─────────────────┘
```

```mermaid
graph TD
    A[Sensor Layer<br/>Raspberry Pi] -->|MQTT<br/>HiveMQ Cloud| B[FastAPI Backend]
    B -->|Store| C[SQLite Database]
    B -->|Inference| D[ML Service]
    D -->|Results| C
    B -->|REST API| E[Frontend Dashboard]
    B -->|WebSocket| E
    C -->|Query| B
    
    style B fill:#4CAF50,stroke:#2E7D32,color:#fff
    style C fill:#2196F3,stroke:#1565C0,color:#fff
    style D fill:#FF9800,stroke:#E65100,color:#fff
    style E fill:#9C27B0,stroke:#6A1B9A,color:#fff
```

---

## 🔄 Data Flow

1. **Sensor Layer** publishes telemetry to MQTT topic
2. **MQTT Consumer** (background task) receives the packet
3. **Database** stores raw telemetry → `telemetry_raw` table
4. **ML Service** runs inference (anomaly detection + power prediction)
5. **Database** stores ML results → `predictions` table
6. **Device Status** updated → `device_status` table
7. **WebSocket** broadcasts enriched packet to connected frontends
8. **REST API** serves historical data on demand

### Telemetry Packet Flow

**Sensor publishes (raw):**
```json
{
  "device_id": "NODE_AURION_PI_001",
  "sensors": {
    "power": { "voltage": 12.5, "current": 1.2 },
    "environment": { "temperature": 28.4, "humidity": 55.2 },
    "system": { "wifi_rssi": -60, "free_memory": 428000 }
  }
}
```

**Backend broadcasts (enriched):**
```json
{
  "device_id": "NODE_AURION_PI_001",
  "sensors": { "..." },
  "predictions": {
    "predicted_power": 15.2,
    "predicted_voltage": 12.8,
    "anomaly_score": 0.12,
    "is_anomaly": false,
    "model_version": "production-v1.0"
  }
}
```

---

## 📁 Project Structure

```
Node.Aurion/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint (lifespan, CORS, routers)
│   │   ├── core/
│   │   │   ├── config.py        # MQTT, DB, ML configuration
│   │   │   └── logging.py       # Structured logging setup
│   │   ├── mqtt/
│   │   │   └── consumer.py      # MQTT subscriber (HiveMQ Cloud, TLS)
│   │   ├── db/
│   │   │   ├── session.py       # Async SQLite engine
│   │   │   ├── models.py        # ORM models (4 tables)
│   │   │   └── crud.py          # CRUD operations
│   │   ├── api/
│   │   │   ├── telemetry.py     # REST endpoints
│   │   │   ├── database.py      # DB stats endpoints
│   │   │   └── websocket.py     # WebSocket live stream
│   │   ├── services/
│   │   │   └── ml_service.py    # ML inference (anomaly + prediction)
│   │   └── schemas/
│   │       └── telemetry.py     # Pydantic schemas
│   ├── models/
│   │   ├── anomaly_model.pkl
│   │   ├── power_prediction_model.pkl
│   │   └── train_isolation_forest.pkl
│   ├── requirements.txt
│   ├── start.bat                # Windows startup
│   └── start.sh                 # Linux/Mac startup
│
├── sensor_layer/
│   ├── sensor_layer.py          # Telemetry publisher (Raspberry Pi)
│   └── ws_bridge.py             # WebSocket bridge
│
├── frontend/
│   └── index.html               # Real-time dashboard (WebSocket + Charts)
│
├── docs/
│   └── screenshots/             # Project screenshots for README
│
├── aurion DB/
│   └── schema.sql               # Database schema reference
│
└── requirements.txt             # Root-level dependencies
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- pip
- Network access to HiveMQ Cloud

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/Node.Aurion.git
cd Node.Aurion
```

### 2. Start the Backend

**Windows:**
```cmd
cd backend
start.bat
```

**Linux / Mac / Raspberry Pi:**
```bash
cd backend
chmod +x start.sh
./start.sh
```

**Manual setup:**
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Start the Sensor Layer (Raspberry Pi)
```bash
cd sensor_layer
python -m sensor_layer
```

### 4. Open the Dashboard
```bash
cd frontend
python -m http.server 8080
```
Open `http://localhost:8080/` in your browser.

---

## 🧠 REST API

| Endpoint | Method | Description |
|---|---|---|
| `/api/telemetry/latest` | GET | Latest telemetry records (filterable) |
| `/api/telemetry/history` | GET | Historical data with time range filters |
| `/api/devices` | GET | All registered devices and status |
| `/api/devices/{device_id}` | GET | Specific device status |
| `/api/database/stats` | GET | Database statistics (record counts, size) |
| `/api/database/latest` | GET | Latest 10 rows from each table |
| `/api/status` | GET | System status (MQTT connection, device count) |
| `/api/health` | GET | Health check |
| `ws://host:8000/ws/live` | WS | Real-time telemetry stream |

**Swagger Docs:** `http://localhost:8000/docs`

---

## 🗄️ Database Schema

| Table | Purpose |
|---|---|
| `telemetry_raw` | Raw sensor data — power (voltage, current, power, battery_soc), environment (temperature, humidity, light_level, pressure), system (wifi_rssi, free_memory, uptime) |
| `predictions` | ML inference results — predicted values, anomaly score, is_anomaly flag, model version |
| `device_status` | Device health — status (operational/degraded/offline), health (good/warning/critical), message counts |
| `system_logs` | System events and error logs |

---

## 🤖 ML Integration

The ML service supports **hot-swappable models** — place your trained `.pkl` files in `backend/models/` and restart the backend.

### Models

| Model | File | Input | Output |
|---|---|---|---|
| **Anomaly Detection** | `anomaly_model.pkl` | `[voltage, current, temperature, humidity]` | Score 0.0 (normal) → 1.0 (anomaly) |
| **Power Prediction** | `power_prediction_model.pkl` | `[voltage, current, temperature]` | Predicted power (watts) |

### Model Version Indicators

| `model_version` | Meaning |
|---|---|
| `production-v1.0` | ✅ Both models loaded |
| `hybrid-v1.0` | ⚠️ Only one model loaded |
| `stub-v1.0` | ❌ No models (using rule-based fallback) |

### Anomaly Thresholds (Solar Panel Tuned)

| Parameter | Threshold Range | Severity |
|---|---|---|
| Voltage | 10.5 – 15.0 V | 0.4 (low) / 0.5 (over) |
| Current | 0.2 – 2.5 A | 0.3 |
| Temperature | -10 – 65 °C | 0.3 (freeze) / 0.4 (overheat) |

### Adding Custom Models

1. Place `.pkl` / `.joblib` files in `backend/models/`
2. Restart the backend — models auto-load
3. If input features differ, edit `backend/app/services/ml_service.py`

---

## ⚙️ Configuration

Edit `backend/app/core/config.py` or create a `.env` file:

```env
MQTT_BROKER=your-broker-url.hivemq.cloud
MQTT_PORT=8883
MQTT_USERNAME=your_username
MQTT_PASSWORD=your_password
MQTT_TOPIC=nodeaurion/telemetry/#
SQLITE_PATH=node_aurion.db
```

---

## 🍓 Raspberry Pi Deployment

1. Copy `backend/` and `sensor_layer/` to the Pi
2. Install dependencies:
   ```bash
   cd backend && pip install -r requirements.txt
   ```
3. Start the sensor layer:
   ```bash
   cd sensor_layer && python -m sensor_layer
   ```
4. Start the backend:
   ```bash
   cd backend && ./start.sh
   ```
5. On your PC, open the dashboard and update the WebSocket URL to the Pi's IP:
   ```javascript
   const ws = new WebSocket('ws://<PI_IP>:8000/ws/live');
   ```

---

## 🐛 Troubleshooting

| Problem | Fix |
|---|---|
| MQTT not connecting | Check HiveMQ credentials in config. Verify port 8883 is open. |
| Database errors | Delete `node_aurion.db` to reset. Check file permissions. |
| WebSocket not receiving | Ensure `sensor_layer.py` is publishing. Check MQTT consumer logs. |
| Models not loading | Verify filenames: `anomaly_model.pkl`, `power_prediction_model.pkl`. Install `numpy`, `scikit-learn`. |
| Backend won't start | Check port 8000 is free. Verify `requirements.txt` installed. |

---

## 📄 License

This project is developed as a capstone project.
