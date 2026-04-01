#!/usr/bin/env python3
"""
Node.Aurion Sensor Layer - Raspberry Pi 4B
Simulated telemetry publisher → HiveMQ Cloud (MQTT over TLS)

- Generates realistic power + environmental + system data
- Validates ranges before publish
- Publishes telemetry + periodic status
"""

import json
import random
import time
import math
import logging
import ssl
import subprocess
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

try:
    import psutil
except ImportError:
    psutil = None

# ========== CONFIGURATION ==========

DEVICE_ID = "NODE_AURION_PI_001"  # You can keep the old ID if you want

# HiveMQ Cloud details (replace with your actual values)
MQTT_BROKER = "f5100f9ce8424e979144215dbe0aa1d7.s1.eu.hivemq.cloud"
MQTT_PORT = 8883
MQTT_USERNAME = "ESP_valid"
MQTT_PASSWORD = "jfvyzm9ZhJuz9Am"

TELEMETRY_TOPIC = f"nodeaurion/telemetry/{DEVICE_ID}"
STATUS_TOPIC = f"nodeaurion/status/{DEVICE_ID}/health"

PUBLISH_INTERVAL_SECONDS = 10
STATUS_EVERY_N_MESSAGES = 10

# ========== LOGGING SETUP ==========

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("node_aurion.sensor_layer")


# ========== SENSOR MANAGER ==========

class SensorManager:
    def __init__(self, device_id: str):
        self.device_id = device_id
        self.error_count = 0
        self.last_battery_soc = 80.0
        self.start_time = time.time()

    def generate_realistic_sensor_data(self) -> dict:
        """Generate realistic simulated telemetry for power + environment + system."""
        now = time.time()
        time_factor = (now % 86400) / 86400.0  # 0..1 over 24h

        # Power
        voltage = round(5.0 + random.uniform(-0.3, 0.3), 2)
        current = round(0.8 + random.uniform(-0.3, 0.3), 2)
        power = round(voltage * current, 2)

        # Battery SOC – slowly drifting
        battery_soc = max(20.0, min(100.0, self.last_battery_soc + random.uniform(-2, 1)))
        self.last_battery_soc = battery_soc

        # Temperature – sinusoidal over day
        base_temp = 25 + 8 * math.sin(time_factor * 2 * math.pi)
        temperature = round(base_temp + random.uniform(-1, 1), 1)

        # Humidity – inversely tied to temp
        humidity = round(70 - (temperature - 25) * 2 + random.uniform(-5, 5), 1)
        humidity = max(30.0, min(95.0, humidity))

        # Light – day/night cycle
        hour_of_day = (now % 86400) / 3600.0
        if 6 <= hour_of_day <= 18:
            light_level = round(
                500
                + 500 * math.sin((time_factor - 0.25) * 2 * math.pi)
                + random.uniform(-100, 100),
                0,
            )
            light_level = max(0.0, light_level)
        else:
            light_level = round(random.uniform(0, 50), 0)

        # Pressure – small fluctuations
        pressure = round(1013 + random.uniform(-5, 5), 2)

        # System metrics
        wifi_rssi = self.get_wifi_rssi()
        free_memory = self.get_free_memory_kb()
        uptime = int(time.time() - self.start_time)

        telemetry = {
            "device_id": self.device_id,
            "timestamp": self.get_iso_timestamp(),
            "sensors": {
                "power": {
                    "voltage": voltage,
                    "current": current,
                    "power": power,
                    "battery_soc": round(battery_soc, 1),
                },
                # NOTE: key is "environment" to match your project spec
                "environment": {
                    "temperature": temperature,
                    "humidity": humidity,
                    "light_level": light_level,
                    "pressure": pressure,
                },
                "system": {
                    "wifi_rssi": wifi_rssi,
                    "free_memory": free_memory,
                    "uptime": uptime,
                },
            },
            "status": {
                "charging": battery_soc < 90,
                "health": "good" if self.error_count < 5 else "degraded",
                "last_error": None if self.error_count == 0 else f"Error count: {self.error_count}",
            },
        }
        return telemetry

    @staticmethod
    def get_iso_timestamp() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def get_free_memory_kb() -> int:
        if psutil is not None:
            try:
                mem = psutil.virtual_memory()
                return int(mem.available / 1024)
            except Exception as e:
                logger.debug(f"psutil error: {e}")
        # Fallback
        return 0

    @staticmethod
    def get_wifi_rssi() -> int:
        """
        Rough WiFi RSSI using `iwconfig`.
        If anything fails, return a default value.
        """
        try:
            output = subprocess.check_output(
                ["iwconfig"], stderr=subprocess.DEVNULL, text=True
            )
            for line in output.splitlines():
                if "Signal level" in line:
                    # Example: "Link Quality=70/70  Signal level=-40 dBm"
                    if "Signal level=" in line:
                        part = line.split("Signal level=")[1]
                        value = part.split()[0]  # e.g. "-40"
                        return int(value)
        except Exception as e:
            logger.debug(f"Failed to read WiFi RSSI: {e}")
        return -60  # fallback reasonable RSSI


# ========== DATA VALIDATOR ==========

class DataValidator:
    """Validate sensor data ranges before publishing."""
    def __init__(self):
        self.ranges = {
            "voltage": (3.0, 6.0),
            "current": (0.0, 2.0),
            "power": (0.0, 12.0),
            "battery_soc": (0.0, 100.0),
            "temperature": (-10.0, 50.0),
            "humidity": (0.0, 100.0),
            "light_level": (0.0, 100000.0),
            "pressure": (900.0, 1100.0),
        }

    def validate(self, data: dict) -> tuple[bool, list[str]]:
        errors = []

        power = data["sensors"]["power"]
        environment = data["sensors"]["environment"]

        # Power fields
        for key, (min_val, max_val) in self.ranges.items():
            if key in power:
                value = power[key]
                if not (min_val <= value <= max_val):
                    errors.append(f"Power {key} out of range: {value}")

        # Environmental fields
        for key, (min_val, max_val) in self.ranges.items():
            if key in environment:
                value = environment[key]
                if not (min_val <= value <= max_val):
                    errors.append(f"Environment {key} out of range: {value}")

        return len(errors) == 0, errors


# ========== MQTT MANAGER ==========

class MQTTManager:
    def __init__(self, broker, port, username, password, client_id):
        self.broker = broker
        self.port = port
        self.username = username
        self.password = password
        self.client_id = client_id

        self.client = mqtt.Client(client_id=self.client_id, clean_session=True)
        self.client.username_pw_set(self.username, self.password)

        # TLS setup – for now, accept any cert (dev mode)
        self.client.tls_set(
            certfile=None,
            keyfile=None,
            cert_reqs=ssl.CERT_NONE,
            tls_version=ssl.PROTOCOL_TLS_CLIENT,
        )
        self.client.tls_insecure_set(True)

        self.connected = False
        self.last_connect_attempt = 0
        self.reconnect_interval = 10  # seconds

        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    # ---- Callbacks ----
    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self.connected = True
            logger.info("✅ Connected to MQTT broker")
        else:
            logger.error(f"❌ MQTT connection failed with code {rc}")
            self.connected = False

    def _on_disconnect(self, client, userdata, rc, properties=None):
        self.connected = False
        if rc != 0:
            logger.warning(f"⚠️ Unexpected MQTT disconnect (rc={rc})")

    @staticmethod
    def _on_message(client, userdata, msg):
        logger.info(f"MQTT message on {msg.topic}: {msg.payload.decode(errors='ignore')}")

    # ---- Public API ----
    def connect(self) -> bool:
        now = time.time()
        if now - self.last_connect_attempt < self.reconnect_interval:
            return self.connected

        self.last_connect_attempt = now
        try:
            logger.info(f"Connecting to MQTT {self.broker}:{self.port} ...")
            self.client.connect(self.broker, self.port, keepalive=60)
            self.client.loop_start()
            # Give it a moment to establish
            time.sleep(1)
            return self.connected
        except Exception as e:
            logger.error(f"❌ MQTT connection exception: {e}")
            self.connected = False
            return False

    def is_connected(self) -> bool:
        return self.connected

    def check_connection(self) -> bool:
        if not self.connected:
            return self.connect()
        return True

    def publish_json(self, topic: str, payload_obj: dict) -> bool:
        if not self.check_connection():
            return False

        try:
            payload = json.dumps(payload_obj)
            info = self.client.publish(topic, payload, qos=1)
            info.wait_for_publish()
            if info.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"📤 Published to {topic}")
                return True
            else:
                logger.error(f"❌ Publish failed (rc={info.rc}) for topic {topic}")
                return False
        except Exception as e:
            logger.error(f"❌ Exception during publish to {topic}: {e}")
            self.connected = False
            return False

    def disconnect(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            pass
        finally:
            self.connected = False
            logger.info("🔌 Disconnected from MQTT broker")


# ========== MAIN LOOP ==========

def main():
    logger.info("🚀 Node.Aurion Sensor Layer (Raspberry Pi) starting...")

    sensor_manager = SensorManager(DEVICE_ID)
    validator = DataValidator()
    mqtt_manager = MQTTManager(
        broker=MQTT_BROKER,
        port=MQTT_PORT,
        username=MQTT_USERNAME,
        password=MQTT_PASSWORD,
        client_id=DEVICE_ID,
    )

    message_count = 0

    while True:
        try:
            # Ensure MQTT connection
            if not mqtt_manager.check_connection():
                logger.warning("MQTT not connected, retrying after delay...")
                time.sleep(5)
                continue

            # Generate data
            telemetry = sensor_manager.generate_realistic_sensor_data()
            message_count += 1

            # Validate data
            is_valid, errors = validator.validate(telemetry)
            if not is_valid:
                sensor_manager.error_count += 1
                logger.error(f"❌ Data validation errors: {errors}")
                time.sleep(2)
                continue

            # Publish telemetry
            if not mqtt_manager.publish_json(TELEMETRY_TOPIC, telemetry):
                sensor_manager.error_count += 1
                time.sleep(2)
                continue

            # Publish status every N messages
            if message_count % STATUS_EVERY_N_MESSAGES == 0:
                status_payload = {
                    "device_id": DEVICE_ID,
                    "timestamp": SensorManager.get_iso_timestamp(),
                    "status": "operational",
                    "message_count": message_count,
                    "error_count": sensor_manager.error_count,
                    "mqtt_connected": mqtt_manager.is_connected(),
                }
                mqtt_manager.publish_json(STATUS_TOPIC, status_payload)

            time.sleep(PUBLISH_INTERVAL_SECONDS)

        except KeyboardInterrupt:
            logger.info("KeyboardInterrupt received, shutting down...")
            break
        except Exception as e:
            sensor_manager.error_count += 1
            logger.exception(f"⚠️ Error in main loop: {e}")
            time.sleep(5)

    mqtt_manager.disconnect()


if __name__ == "__main__":
    main()
