# Node.Aurion FastAPI Backend

Complete backend implementation for the Node.Aurion IoT telemetry system.

## Features

✅ **MQTT Consumer** - Subscribes to HiveMQ Cloud telemetry topic  
✅ **SQLite Database** - Persistent storage with 4 tables  
✅ **ML Integration** - Anomaly detection and prediction (stub ready for real models)  
✅ **REST API** - Query telemetry history and device status  
✅ **WebSocket** - Live streaming of enriched telemetry packets  
✅ **Device Management** - Track device health and status  

## Architecture

```
MQTT (HiveMQ) → FastAPI Backend → SQLite DB
                      ↓
                WebSocket/REST
                      ↓
              Frontend Dashboard
```

## Database Tables

1. **telemetry_raw** - Raw sensor data (power, environment, system)
2. **predictions** - ML inference results (anomaly scores, predictions)
3. **device_status** - Device health tracking
4. **system_logs** - System events and errors

## API Endpoints

### Telemetry
- `GET /api/telemetry/latest` - Latest telemetry records
- `GET /api/telemetry/history` - Historical data with filters

### Devices
- `GET /api/devices` - All registered devices
- `GET /api/devices/{device_id}` - Specific device status

### System
- `GET /api/status` - System status (MQTT, devices)
- `GET /api/health` - Health check

### WebSocket
- `WS /ws/live` - Live telemetry stream

## Installation

### Option 1: Using startup script (Recommended)

**Linux/Mac:**
```bash
cd backend
chmod +x start.sh
./start.sh
```

**Windows:**
```cmd
cd backend
start.bat
```

### Option 2: Manual setup

1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# OR
venv\Scripts\activate  # Windows
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the server:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Configuration

Edit `app/core/config.py` or create `.env` file:

```env
MQTT_BROKER=f5100f9ce8424e979144215dbe0aa1d7.s1.eu.hivemq.cloud
MQTT_PORT=8883
MQTT_USERNAME=your username
MQTT_PASSWORD=your password
MQTT_TOPIC=nodeaurion/telemetry/#
SQLITE_PATH=node_aurion.db
```

## Testing

### 1. Check API documentation
Open browser: `http://localhost:8000/docs`

### 2. Test REST endpoints
```bash
# Health check
curl http://localhost:8000/api/health

# System status
curl http://localhost:8000/api/status

# Latest telemetry
curl http://localhost:8000/api/telemetry/latest
```

### 3. Test WebSocket
Use the frontend dashboard or a WebSocket client to connect to `ws://localhost:8000/ws/live`

## ML Model Integration

The ML service is currently using stub models. To integrate real trained models:

1. Place model files in `models/` directory:
   - `anomaly_model.pkl`
   - `prediction_model.pkl`

2. Update `app/services/ml_service.py`:
   - Replace stub methods with real model loading
   - Use `pickle.load()` or your ML framework's loader

3. No other code changes needed!

## Logs

- **Console output** - Real-time logs
- **backend.log** - Persistent log file

## Deployment on Raspberry Pi

1. Copy entire `backend/` folder to Pi
2. Run startup script
3. Backend will:
   - Connect to MQTT broker
   - Create database
   - Start consuming telemetry
   - Serve API on port 8000

## Troubleshooting

**MQTT not connecting:**
- Check HiveMQ credentials in config
- Verify network connectivity
- Check firewall settings (port 8883)

**Database errors:**
- Delete `node_aurion.db` to reset
- Check file permissions

**WebSocket not receiving data:**
- Ensure sensor_layer.py is publishing to MQTT
- Check MQTT consumer logs
- Verify WebSocket connection in browser console

## Project Structure

```
backend/
 ├── app/
 │   ├── main.py                # FastAPI entrypoint
 │   ├── core/
 │   │   ├── config.py          # Configuration
 │   │   └── logging.py         # Logging setup
 │   ├── mqtt/
 │   │   └── consumer.py        # MQTT subscriber
 │   ├── db/
 │   │   ├── session.py         # Database engine
 │   │   ├── models.py          # ORM models
 │   │   └── crud.py            # Database operations
 │   ├── api/
 │   │   ├── telemetry.py       # REST endpoints
 │   │   └── websocket.py       # WebSocket endpoint
 │   ├── services/
 │   │   └── ml_service.py      # ML inference
 │   └── schemas/
 │       └── telemetry.py       # Pydantic schemas
 ├── requirements.txt
 ├── start.sh                   # Linux/Mac startup
 ├── start.bat                  # Windows startup
 └── README.md
```

## Next Steps

1. ✅ Backend is complete and ready to test
2. Start sensor_layer.py on Pi (publishes MQTT)
3. Start this FastAPI backend (consumes MQTT + serves API)
4. Connect frontend dashboard to WebSocket endpoint
5. (Optional) Integrate real ML models when ready
