"""
MQTT Consumer for Node.Aurion backend.
Subscribes to HiveMQ telemetry topic, processes packets, stores in DB, runs ML inference.
"""
import asyncio
import json
import ssl
from typing import Set
import paho.mqtt.client as mqtt
from app.core.config import settings
from app.core.logging import logger
from app.db import crud
from app.services.ml_service import ml_service

# Global state
mqtt_client: mqtt.Client = None
connected = False
ws_clients: Set = set()  # WebSocket clients for live broadcast

def on_connect(client, userdata, flags, rc):
    """MQTT connection callback"""
    global connected
    if rc == 0:
        connected = True
        logger.info(f"✅ MQTT connected to {settings.MQTT_BROKER}")
        
        # Subscribe to telemetry topic
        result, mid = client.subscribe(settings.MQTT_TOPIC, qos=1)
        logger.info(f"📡 Subscribed to {settings.MQTT_TOPIC} (result={result}, mid={mid})")
    else:
        connected = False
        logger.error(f"❌ MQTT connection failed with code {rc}")

def on_disconnect(client, userdata, rc):
    """MQTT disconnection callback"""
    global connected
    connected = False
    if rc != 0:
        logger.warning(f"⚠️ Unexpected MQTT disconnect (rc={rc})")

# Queue for messages from MQTT thread to async loop
message_queue = asyncio.Queue()

def on_message(client, userdata, msg):
    """MQTT message callback - processes incoming telemetry"""
    try:
        payload_str = msg.payload.decode("utf-8")
        payload = json.loads(payload_str)
        
        logger.info(f"📥 MQTT message from {msg.topic}: device={payload.get('device_id')}")
        
        # Put message in queue for async processing
        try:
            message_queue.put_nowait(payload)
        except asyncio.QueueFull:
            logger.warning("Message queue full, dropping packet")
        
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON in MQTT message: {e}")
    except Exception as e:
        logger.exception(f"❌ Error processing MQTT message: {e}")

async def process_telemetry(payload: dict):
    """
    Process telemetry packet:
    1. Store raw data in DB
    2. Run ML inference
    3. Store predictions in DB
    4. Update device status
    5. Broadcast to WebSocket clients
    """
    try:
        device_id = payload.get("device_id", "unknown")
        
        # 1. Store telemetry
        telemetry_id = await crud.insert_telemetry(payload)
        logger.debug(f"💾 Stored telemetry (id={telemetry_id})")
        
        # 2. Run ML inference
        prediction = ml_service.predict(payload)
        
        # 3. Store prediction
        await crud.insert_prediction(prediction, telemetry_id=telemetry_id)
        logger.debug(f"🤖 Stored ML prediction (anomaly={prediction['anomaly_score']:.3f})")
        
        # 4. Update device status
        status_health = payload.get("status", {}).get("health", "good")
        await crud.update_device_status(
            device_id=device_id,
            status="operational",
            health=status_health,
            mqtt_connected=True
        )
        
        # 5. Broadcast enriched packet to WebSocket clients
        enriched_packet = {
            **payload,
            "predictions": {
                "predicted_power": prediction["predicted_power"],
                "predicted_voltage": prediction["predicted_voltage"],
                "anomaly_score": prediction["anomaly_score"],
                "is_anomaly": prediction["is_anomaly"],
                "model_version": prediction["model_version"]
            }
        }
        
        await broadcast_to_websockets(enriched_packet)
        
    except Exception as e:
        logger.exception(f"❌ Error in process_telemetry: {e}")
        await crud.log_system_event("ERROR", f"Telemetry processing error: {e}", connected)

async def broadcast_to_websockets(data: dict):
    """Broadcast data to all connected WebSocket clients"""
    if not ws_clients:
        return
    
    message = json.dumps(data)
    dead_clients = set()
    
    for ws in ws_clients:
        try:
            await ws.send_text(message)
        except Exception as e:
            logger.debug(f"WebSocket send failed: {e}")
            dead_clients.add(ws)
    
    # Remove dead clients
    for ws in dead_clients:
        ws_clients.discard(ws)

def setup_mqtt_client() -> mqtt.Client:
    """Configure MQTT client with TLS and callbacks"""
    client = mqtt.Client(
        client_id=settings.MQTT_CLIENT_ID,
        clean_session=True,
        protocol=mqtt.MQTTv311  # Use MQTT 3.1.1 for better compatibility
    )
    
    # Set credentials
    client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)
    
    # Configure TLS
    if settings.MQTT_TLS:
        client.tls_set(
            certfile=None,
            keyfile=None,
            cert_reqs=ssl.CERT_NONE if not settings.MQTT_TLS_VERIFY else ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLS_CLIENT
        )
        if not settings.MQTT_TLS_VERIFY:
            client.tls_insecure_set(True)
    
    # Set callbacks
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    
    return client

async def start_mqtt_consumer():
    """
    Start MQTT consumer as background task.
    This runs continuously and processes incoming telemetry.
    """
    global mqtt_client, message_queue
    
    logger.info("🚀 Starting MQTT consumer...")
    
    # Initialize message queue
    message_queue = asyncio.Queue(maxsize=100)
    
    mqtt_client = setup_mqtt_client()
    
    try:
        # Connect to broker
        logger.info(f"Connecting to MQTT broker {settings.MQTT_BROKER}:{settings.MQTT_PORT}...")
        mqtt_client.connect(settings.MQTT_BROKER, settings.MQTT_PORT, keepalive=60)
        
        # Start network loop in background thread
        mqtt_client.loop_start()
        
        logger.info(f"🔄 MQTT consumer running (broker={settings.MQTT_BROKER}:{settings.MQTT_PORT})")
        
        # Process messages from queue
        while True:
            try:
                # Wait for message with timeout
                payload = await asyncio.wait_for(message_queue.get(), timeout=10.0)
                await process_telemetry(payload)
            except asyncio.TimeoutError:
                # No message received, check connection health
                if not connected:
                    logger.warning("⚠️ MQTT not connected, attempting reconnect...")
                    try:
                        mqtt_client.reconnect()
                    except Exception as e:
                        logger.error(f"Reconnect failed: {e}")
    
    except Exception as e:
        logger.exception(f"❌ MQTT consumer error: {e}")
        await crud.log_system_event("ERROR", f"MQTT consumer crashed: {e}", False)
    finally:
        if mqtt_client:
            mqtt_client.loop_stop()
            mqtt_client.disconnect()
            logger.info("🔌 MQTT consumer stopped")

def get_mqtt_status() -> dict:
    """Get current MQTT connection status"""
    return {
        "connected": connected,
        "broker": settings.MQTT_BROKER,
        "port": settings.MQTT_PORT,
        "topic": settings.MQTT_TOPIC
    }
