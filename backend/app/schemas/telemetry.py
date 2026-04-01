"""
Pydantic schemas for telemetry and predictions.
"""
from pydantic import BaseModel
from typing import Optional

class TelemetryRawSchema(BaseModel):
    id: Optional[int]
    timestamp: str
    device_id: str
    voltage: Optional[float]
    current: Optional[float]
    power: Optional[float]
    battery_soc: Optional[float]
    temperature: Optional[float]
    humidity: Optional[float]
    light_level: Optional[float]
    pressure: Optional[float]
    wifi_rssi: Optional[int]
    free_memory: Optional[int]
    uptime: Optional[int]

class PredictionSchema(BaseModel):
    id: Optional[int]
    timestamp: str
    device_id: str
    predicted_voltage: Optional[float]
    predicted_power: Optional[float]
    anomaly_score: Optional[float]
    model_version: Optional[str]
