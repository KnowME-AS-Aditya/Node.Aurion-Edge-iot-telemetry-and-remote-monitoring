#!/usr/bin/env python3
"""
WebSocket bridge for Node.Aurion sensor layer.

Subscribes to the telemetry MQTT topic (from sensor_layer) and broadcasts
incoming JSON payloads to connected WebSocket clients.

Run from project root so imports resolve: `python -m sensor_layer.ws_bridge`
"""
import asyncio
import json
import logging
import random
import ssl
import threading

import websockets
import paho.mqtt.client as mqtt

MQTT_BROKER = "f5100f9ce8424e979144215dbe0aa1d7.s1.eu.hivemq.cloud"
MQTT_PORT = 8883
MQTT_USERNAME = "ESP_valid"
MQTT_PASSWORD = "jfvyzm9ZhJuz9Am"

SUB_TOPIC = "nodeaurion/telemetry/#"

logging.basicConfig(level=logging.INFO)
LOG = logging.getLogger("ws-bridge")

clients = set()
event_loop: asyncio.AbstractEventLoop | None = None


# ---------- MQTT CALLBACKS (RUN ON PAHO THREAD) ----------

def on_connect(client, userdata, flags, rc):
    LOG.info(f"MQTT connected rc={rc}")
    if rc == 0:
        result, mid = client.subscribe(SUB_TOPIC, qos=1)
        LOG.info(f"Subscribed to {SUB_TOPIC} result={result} mid={mid}")

def on_message(client, userdata, msg):
    payload = msg.payload.decode(errors="ignore")
    LOG.info(f"MQTT message received: {msg.topic}")

    if event_loop and clients:
        asyncio.run_coroutine_threadsafe(
            broadcast(payload),
            event_loop
        )


# ---------- WEBSOCKET ----------
def enrich_packet(packet: dict) -> dict:
    power = packet.get("sensors", {}).get("power", {})
    voltage = power.get("voltage", 0.0)
    current = power.get("current", 0.0)

    predicted_power = round(voltage * current + random.uniform(-0.2, 0.2), 2)

    packet["predictions"] = {
        "predicted_power": predicted_power,
        "predicted_voltage": round(voltage + random.uniform(-0.05, 0.05), 2),
        "anomaly_score": round(random.random() * 0.1, 3),
        "model_version": "edge-sim-v1"
    }
    return packet


async def broadcast(message: str):
    dead = set()
    for ws in clients:
        try:
            packet = json.loads(message)
            packet = enrich_packet(packet)
            await ws.send(json.dumps(packet))
        except Exception:
            dead.add(ws)

    for ws in dead:
        clients.discard(ws)

async def ws_handler(ws):
    LOG.info("WebSocket client connected")
    clients.add(ws)
    try:
        await ws.wait_closed()
    finally:
        clients.discard(ws)
        LOG.info("WebSocket client disconnected")


# ---------- MAIN ----------

async def _main_async():
    """Async entrypoint: start MQTT (background) and run the WebSocket server."""
    global event_loop

    # Make the running loop available to MQTT callbacks
    event_loop = asyncio.get_running_loop()

    # Start MQTT client on its own thread (paho uses background thread for network IO)
    mqtt_client = mqtt.Client()
    mqtt_client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    mqtt_client.tls_set(cert_reqs=ssl.CERT_NONE)
    mqtt_client.tls_insecure_set(True)

    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message

    mqtt_client.connect(MQTT_BROKER, MQTT_PORT)
    mqtt_client.loop_start()

    # Start WebSocket server (creates server with the running loop)
    server = await websockets.serve(ws_handler, "0.0.0.0", 8765)
    LOG.info("WebSocket server running at ws://localhost:8765")

    try:
        # Keep running until cancelled
        await asyncio.Future()
    finally:
        server.close()
        await server.wait_closed()
        try:
            mqtt_client.loop_stop()
            mqtt_client.disconnect()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        asyncio.run(_main_async())
    except KeyboardInterrupt:
        LOG.info("WebSocket bridge stopped by user")
