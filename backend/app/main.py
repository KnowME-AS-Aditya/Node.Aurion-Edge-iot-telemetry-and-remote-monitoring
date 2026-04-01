"""
FastAPI entrypoint for Node.Aurion backend.
Central orchestration layer: handles REST, WebSocket, background MQTT consumer, DB, and ML stub.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio

from app.core.config import settings
from app.core.logging import logger
from app.db.session import engine, Base
from app.api.telemetry import router as telemetry_router
from app.api.websocket import router as websocket_router
from app.api.database import router as database_router
from app.mqtt.consumer import start_mqtt_consumer

# Background task handle
mqtt_task = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown"""
    global mqtt_task
    
    # Startup
    logger.info("🚀 Node.Aurion Backend starting...")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Database tables created")
    
    # Start MQTT consumer as background task
    mqtt_task = asyncio.create_task(start_mqtt_consumer())
    logger.info("✅ MQTT consumer task started")
    
    yield
    
    # Shutdown
    logger.info("🛑 Node.Aurion Backend shutting down...")
    if mqtt_task:
        mqtt_task.cancel()
        try:
            await mqtt_task
        except asyncio.CancelledError:
            pass
    logger.info("✅ Shutdown complete")

# Create FastAPI app
app = FastAPI(
    title="Node.Aurion Backend",
    version="1.0.0",
    description="Central backend for Node.Aurion IoT telemetry system",
    lifespan=lifespan
)

# CORS middleware - allow frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(telemetry_router)
app.include_router(websocket_router)
app.include_router(database_router, prefix="/api/database", tags=["database"])

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Node.Aurion Backend",
        "version": "1.0.0",
        "status": "operational"
    }

