"""
REST endpoints for telemetry, predictions, and device status.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from app.db import crud
from app.mqtt.consumer import get_mqtt_status
from app.core.logging import logger

router = APIRouter(prefix="/api", tags=["telemetry"])

# ========== TELEMETRY ENDPOINTS ==========

@router.get("/telemetry/latest")
async def get_latest_telemetry(device_id: Optional[str] = None, limit: int = Query(1, ge=1, le=100)):
    """
    Get latest telemetry records.
    
    Args:
        device_id: Optional device ID filter
        limit: Number of records to return (1-100)
    """
    try:
        records = await crud.get_latest_telemetry(device_id=device_id, limit=limit)
        
        if not records:
            raise HTTPException(status_code=404, detail="No telemetry data found")
        
        # Convert to dict for JSON response
        result = []
        for record in records:
            result.append({
                "id": record.id,
                "timestamp": record.timestamp,
                "device_id": record.device_id,
                "power": {
                    "voltage": record.voltage,
                    "current": record.current,
                    "power": record.power,
                    "battery_soc": record.battery_soc
                },
                "environment": {
                    "temperature": record.temperature,
                    "humidity": record.humidity,
                    "light_level": record.light_level,
                    "pressure": record.pressure
                },
                "system": {
                    "wifi_rssi": record.wifi_rssi,
                    "free_memory": record.free_memory,
                    "uptime": record.uptime
                }
            })
        
        return {"count": len(result), "data": result}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching latest telemetry: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/telemetry/history")
async def get_telemetry_history(
    device_id: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000)
):
    """
    Get telemetry history with optional filters.
    
    Args:
        device_id: Optional device ID filter
        start_time: Start timestamp (ISO format)
        end_time: End timestamp (ISO format)
        limit: Maximum records to return (1-1000)
    """
    try:
        records = await crud.get_telemetry_history(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
            limit=limit
        )
        
        result = []
        for record in records:
            result.append({
                "id": record.id,
                "timestamp": record.timestamp,
                "device_id": record.device_id,
                "voltage": record.voltage,
                "current": record.current,
                "power": record.power,
                "battery_soc": record.battery_soc,
                "temperature": record.temperature,
                "humidity": record.humidity,
                "light_level": record.light_level,
                "pressure": record.pressure,
                "wifi_rssi": record.wifi_rssi,
                "free_memory": record.free_memory,
                "uptime": record.uptime
            })
        
        return {
            "count": len(result),
            "filters": {
                "device_id": device_id,
                "start_time": start_time,
                "end_time": end_time,
                "limit": limit
            },
            "data": result
        }
    
    except Exception as e:
        logger.error(f"Error fetching telemetry history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ========== DEVICE STATUS ENDPOINTS ==========

@router.get("/devices")
async def get_all_devices():
    """Get all registered devices and their status"""
    try:
        devices = await crud.get_all_devices()
        
        result = []
        for device in devices:
            result.append({
                "device_id": device.device_id,
                "status": device.status,
                "health": device.health,
                "last_seen": device.last_seen.isoformat() if device.last_seen else None,
                "message_count": device.message_count,
                "error_count": device.error_count,
                "mqtt_connected": device.mqtt_connected
            })
        
        return {"count": len(result), "devices": result}
    
    except Exception as e:
        logger.error(f"Error fetching devices: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/devices/{device_id}")
async def get_device_status(device_id: str):
    """Get status for a specific device"""
    try:
        device = await crud.get_device_status(device_id)
        
        if not device:
            raise HTTPException(status_code=404, detail=f"Device {device_id} not found")
        
        return {
            "device_id": device.device_id,
            "status": device.status,
            "health": device.health,
            "last_seen": device.last_seen.isoformat() if device.last_seen else None,
            "message_count": device.message_count,
            "error_count": device.error_count,
            "mqtt_connected": device.mqtt_connected
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching device status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ========== SYSTEM STATUS ENDPOINTS ==========

@router.get("/status")
async def get_system_status():
    """Get overall system status including MQTT connection"""
    try:
        mqtt_status = get_mqtt_status()
        devices = await crud.get_all_devices()
        
        return {
            "mqtt": mqtt_status,
            "devices_count": len(devices),
            "backend_version": "1.0.0"
        }
    
    except Exception as e:
        logger.error(f"Error fetching system status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """Simple health check endpoint"""
    return {"status": "healthy", "service": "Node.Aurion Backend"}

