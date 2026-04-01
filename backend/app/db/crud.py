"""
CRUD operations for Node.Aurion backend DB.
Handles telemetry insert, prediction insert, system log insert, and queries.
"""
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import SessionLocal
from app.db.models import TelemetryRaw, Prediction, SystemLog, DeviceStatus
from datetime import datetime
from typing import List, Optional

# ========== INSERT OPERATIONS ==========

async def insert_telemetry(payload: dict) -> int:
    """Insert telemetry data from MQTT payload"""
    async with SessionLocal() as session:
        telemetry = TelemetryRaw(
            timestamp=payload.get("timestamp", datetime.utcnow().isoformat()),
            device_id=payload.get("device_id", "unknown"),
            voltage=payload["sensors"]["power"].get("voltage"),
            current=payload["sensors"]["power"].get("current"),
            power=payload["sensors"]["power"].get("power"),
            battery_soc=payload["sensors"]["power"].get("battery_soc"),
            temperature=payload["sensors"]["environment"].get("temperature"),
            humidity=payload["sensors"]["environment"].get("humidity"),
            light_level=payload["sensors"]["environment"].get("light_level"),
            pressure=payload["sensors"]["environment"].get("pressure"),
            wifi_rssi=payload["sensors"]["system"].get("wifi_rssi"),
            free_memory=payload["sensors"]["system"].get("free_memory"),
            uptime=payload["sensors"]["system"].get("uptime"),
        )
        session.add(telemetry)
        await session.commit()
        await session.refresh(telemetry)
        return telemetry.id

async def insert_prediction(pred: dict, telemetry_id: Optional[int] = None) -> int:
    """Insert ML prediction data"""
    async with SessionLocal() as session:
        prediction = Prediction(
            telemetry_id=telemetry_id,
            timestamp=pred.get("timestamp"),
            device_id=pred.get("device_id"),
            predicted_voltage=pred.get("predicted_voltage"),
            predicted_power=pred.get("predicted_power"),
            anomaly_score=pred.get("anomaly_score"),
            is_anomaly=pred.get("is_anomaly", False),
            model_version=pred.get("model_version")
        )
        session.add(prediction)
        await session.commit()
        await session.refresh(prediction)
        return prediction.id

async def log_system_event(level: str, message: str, mqtt_connected: bool, device_id: str = "backend"):
    """Log system event"""
    async with SessionLocal() as session:
        log = SystemLog(
            device_id=device_id,
            level=level,
            message=message,
            mqtt_connected=mqtt_connected
        )
        session.add(log)
        await session.commit()

async def update_device_status(device_id: str, status: str, health: str, mqtt_connected: bool):
    """Update or create device status"""
    async with SessionLocal() as session:
        # Try to find existing device
        result = await session.execute(
            select(DeviceStatus).where(DeviceStatus.device_id == device_id)
        )
        device = result.scalar_one_or_none()
        
        if device:
            # Update existing
            device.status = status
            device.health = health
            device.mqtt_connected = mqtt_connected
            device.message_count += 1
            device.last_seen = datetime.utcnow()
        else:
            # Create new
            device = DeviceStatus(
                device_id=device_id,
                status=status,
                health=health,
                mqtt_connected=mqtt_connected,
                message_count=1
            )
            session.add(device)
        
        await session.commit()

# ========== QUERY OPERATIONS ==========

async def get_latest_telemetry(device_id: Optional[str] = None, limit: int = 1) -> List[TelemetryRaw]:
    """Get latest telemetry records"""
    async with SessionLocal() as session:
        query = select(TelemetryRaw).order_by(desc(TelemetryRaw.created_at))
        
        if device_id:
            query = query.where(TelemetryRaw.device_id == device_id)
        
        query = query.limit(limit)
        result = await session.execute(query)
        return result.scalars().all()

async def get_telemetry_history(
    device_id: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    limit: int = 100
) -> List[TelemetryRaw]:
    """Get telemetry history with optional filters"""
    async with SessionLocal() as session:
        query = select(TelemetryRaw).order_by(desc(TelemetryRaw.created_at))
        
        if device_id:
            query = query.where(TelemetryRaw.device_id == device_id)
        
        if start_time:
            query = query.where(TelemetryRaw.timestamp >= start_time)
        
        if end_time:
            query = query.where(TelemetryRaw.timestamp <= end_time)
        
        query = query.limit(limit)
        result = await session.execute(query)
        return result.scalars().all()

async def get_device_status(device_id: str) -> Optional[DeviceStatus]:
    """Get device status"""
    async with SessionLocal() as session:
        result = await session.execute(
            select(DeviceStatus).where(DeviceStatus.device_id == device_id)
        )
        return result.scalar_one_or_none()

async def get_all_devices() -> List[DeviceStatus]:
    """Get all device statuses"""
    async with SessionLocal() as session:
        result = await session.execute(select(DeviceStatus))
        return result.scalars().all()

