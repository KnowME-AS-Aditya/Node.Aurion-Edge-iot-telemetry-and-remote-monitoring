"""
Database viewer endpoints for live dashboard
"""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select, func
from app.db.session import SessionLocal
from app.db.models import TelemetryRaw, Prediction, DeviceStatus, SystemLog
import logging
import os

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/stats")
async def get_database_stats():
    """Get live database statistics for dashboard viewer"""
    try:
        async with SessionLocal() as db:
            # Get record counts
            telemetry_count = await db.execute(select(func.count()).select_from(TelemetryRaw))
            telemetry_count = telemetry_count.scalar()
            
            predictions_count = await db.execute(select(func.count()).select_from(Prediction))
            predictions_count = predictions_count.scalar()
            
            device_count = await db.execute(select(func.count()).select_from(DeviceStatus))
            device_count = device_count.scalar()
            
            logs_count = await db.execute(select(func.count()).select_from(SystemLog))
            logs_count = logs_count.scalar()
            
            # Get latest timestamp
            latest_result = await db.execute(
                select(TelemetryRaw.created_at)
                .order_by(TelemetryRaw.created_at.desc())
                .limit(1)
            )
            latest_row = latest_result.first()
            latest_timestamp = latest_row[0] if latest_row else None
            
            # Calculate database size
            db_path = "node_aurion.db"
            db_size_kb = 0
            if os.path.exists(db_path):
                db_size_kb = os.path.getsize(db_path) / 1024
            
            return {
                "telemetry_count": telemetry_count,
                "predictions_count": predictions_count,
                "device_count": device_count,
                "logs_count": logs_count,
                "latest_timestamp": latest_timestamp.isoformat() if latest_timestamp else None,
                "db_size_kb": round(db_size_kb, 2),
                "db_connected": True
            }
    except Exception as e:
        logger.error(f"Error fetching database stats: {e}")
        return {
            "telemetry_count": 0,
            "predictions_count": 0,
            "device_count": 0,
            "logs_count": 0,
            "latest_timestamp": None,
            "db_size_kb": 0,
            "db_connected": False
        }


@router.get("/latest")
async def get_latest_rows(limit: int = 10):
    """Get latest telemetry and prediction rows for live viewer"""
    try:
        async with SessionLocal() as db:
            # Get latest telemetry
            telemetry_result = await db.execute(
                select(TelemetryRaw)
                .order_by(TelemetryRaw.created_at.desc())
                .limit(limit)
            )
            telemetry_rows = telemetry_result.scalars().all()
            
            # Get latest predictions
            predictions_result = await db.execute(
                select(Prediction)
                .order_by(Prediction.created_at.desc())
                .limit(limit)
            )
            prediction_rows = predictions_result.scalars().all()
            
            return {
                "telemetry": [
                    {
                        "timestamp": row.timestamp,
                        "voltage": row.voltage,
                        "current": row.current,
                        "power": row.power,
                        "temperature": row.temperature,
                        "light_level": row.light_level
                    }
                    for row in telemetry_rows
                ],
                "predictions": [
                    {
                        "timestamp": row.timestamp,
                        "predicted_power": row.predicted_power,
                        "anomaly_score": row.anomaly_score,
                        "is_anomaly": row.is_anomaly
                    }
                    for row in prediction_rows
                ]
            }
    except Exception as e:
        logger.error(f"Error fetching latest rows: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch latest rows")
