"""
SQLAlchemy ORM models for Node.Aurion backend.
Defines telemetry_raw, predictions, system_logs tables.
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.session import Base

class TelemetryRaw(Base):
    """Raw telemetry data from sensors"""
    __tablename__ = "telemetry_raw"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(String, nullable=False, index=True)  # ISO format from sensor
    created_at = Column(DateTime(timezone=True), server_default=func.now())  # DB insert time
    device_id = Column(String, nullable=False, index=True)
    
    # Power metrics
    voltage = Column(Float)
    current = Column(Float)
    power = Column(Float)
    battery_soc = Column(Float)
    
    # Environmental metrics
    temperature = Column(Float)
    humidity = Column(Float)
    light_level = Column(Float)
    pressure = Column(Float)
    
    # System metrics
    wifi_rssi = Column(Integer)
    free_memory = Column(Integer)
    uptime = Column(Integer)

class Prediction(Base):
    """ML predictions and anomaly scores"""
    __tablename__ = "predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    telemetry_id = Column(Integer, ForeignKey("telemetry_raw.id"), nullable=True)  # Link to telemetry
    timestamp = Column(String, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    device_id = Column(String, nullable=False, index=True)
    
    # Predictions
    predicted_voltage = Column(Float)
    predicted_power = Column(Float)
    
    # Anomaly detection
    anomaly_score = Column(Float)
    is_anomaly = Column(Boolean, default=False)
    
    # Model metadata
    model_version = Column(String)

class DeviceStatus(Base):
    """Device health and status tracking"""
    __tablename__ = "device_status"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, nullable=False, unique=True, index=True)
    last_seen = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    status = Column(String)  # operational, degraded, offline
    health = Column(String)  # good, warning, critical
    message_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    mqtt_connected = Column(Boolean, default=False)

class SystemLog(Base):
    """System-level logs and events"""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    device_id = Column(String, nullable=False)
    level = Column(String)  # INFO, WARNING, ERROR
    message = Column(Text)
    mqtt_connected = Column(Boolean)
