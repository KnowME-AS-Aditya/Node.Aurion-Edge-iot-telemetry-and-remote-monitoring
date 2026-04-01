"""
WebSocket endpoint for live telemetry + predictions stream.
Receives real-time broadcasts from MQTT consumer.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.core.logging import logger
import app.mqtt.consumer as mqtt_consumer

router = APIRouter(tags=["websocket"])

@router.websocket("/ws/live")
async def websocket_live_stream(websocket: WebSocket):
    """
    WebSocket endpoint for live telemetry streaming.
    Clients connect here to receive real-time enriched telemetry packets.
    """
    await websocket.accept()
    mqtt_consumer.ws_clients.add(websocket)
    
    logger.info(f"✅ WebSocket client connected (total: {len(mqtt_consumer.ws_clients)})")
    
    try:
        # Keep connection alive and wait for messages from client (if any)
        while True:
            # We don't expect messages from client, but need to keep connection alive
            data = await websocket.receive_text()
            
            # Optional: handle client commands (e.g., "ping" -> "pong")
            if data == "ping":
                await websocket.send_text("pong")
    
    except WebSocketDisconnect:
        mqtt_consumer.ws_clients.discard(websocket)
        logger.info(f"❌ WebSocket client disconnected (remaining: {len(mqtt_consumer.ws_clients)})")
    
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        mqtt_consumer.ws_clients.discard(websocket)

