"""
Central configuration for Node.Aurion backend.
All MQTT, DB, and environment settings are defined here.
"""
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # MQTT Configuration (HiveMQ Cloud)
    MQTT_BROKER: str = "f5100f9ce8424e979144215dbe0aa1d7.s1.eu.hivemq.cloud"
    MQTT_PORT: int = 8883
    MQTT_TOPIC: str = "nodeaurion/telemetry/#"
    MQTT_USERNAME: str = "ESP_valid"
    MQTT_PASSWORD: str = "jfvyzm9ZhJuz9Am"
    MQTT_TLS: bool = True
    MQTT_TLS_VERIFY: bool = False  # Disable cert verification for dev
    MQTT_CLIENT_ID: str = "fastapi_backend_001"
    
    # Database Configuration
    SQLITE_PATH: str = "node_aurion.db"
    
    # WebSocket Configuration
    WS_HOST: str = "0.0.0.0"
    WS_PORT: int = 8000
    
    # ML Configuration
    ML_MODEL_PATH: str = "models/"
    ML_ENABLED: bool = True  # Set to False to disable ML inference
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
