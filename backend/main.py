"""
AVERT Central Response Platform - FastAPI Backend
Main application entry point with WebSocket support for real-time alerts
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
import json
import asyncio
from datetime import datetime

from pathlib import Path
from database import engine, get_db, init_db, SessionLocal
from models import FireAlert, WaterSource
from schemas import FireAlertCreate, FireAlertResponse, WaterSourceResponse
from services import (
    create_fire_alert,
    get_fire_alert,
    get_water_sources_nearby,
    get_all_active_alerts,
    get_nearest_water_distance_km,
)
from schemas import AIInsights
from models import AlertSeverity
import os
from base64 import b64decode

app = FastAPI(
    title="AVERT Central Response Platform",
    description="Real-time dashboard for Fire Service & Civil Defence control rooms",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lazy import to avoid circulars
from ai import compute_risk_and_recommendation

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
    async def broadcast(self, message: dict):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.active_connections.remove(conn)

manager = ConnectionManager()

@app.on_event("startup")
async def startup_event():
    try:
        init_db()
    except Exception as e:
        print(f"⚠️  Database initialization note: {e}")
        print("💡 Database will be ready when PostgreSQL container is running")

BASE_DIR = Path(__file__).parent.parent

@app.get("/")
async def read_root():
    html_path = BASE_DIR / "frontend" / "index.html"
    return FileResponse(str(html_path))

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    from fastapi.responses import Response
    return Response(status_code=204)

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


def build_ai_insights(db: Session, lat: float, lon: float, reported: AlertSeverity) -> AIInsights:
    nearest_km = get_nearest_water_distance_km(db, lat, lon, radius_km=1.0)
    # Use UTC hour; optionally localize to Asia/Dhaka later
    hour = datetime.utcnow().hour
    score, level, rec_sev, rationale = compute_risk_and_recommendation(
        hour_24=hour,
        num_water_sources=len(get_water_sources_nearby(db, lat, lon, 1.0)),
        nearest_water_km=nearest_km,
        reported_severity=reported,
    )
    return AIInsights(
        risk_score=round(score, 2),
        risk_level=level,
        recommended_severity=rec_sev,
        rationale=rationale,
    )

UPLOADS_DIR = (BASE_DIR / "frontend" / "static" / "uploads")
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


def _save_snapshot_base64(s: str) -> str:
    try:
        data = s.split(',')[-1]
        raw = b64decode(data)
        filename = f"snapshot_{int(datetime.utcnow().timestamp())}.jpg"
        path = UPLOADS_DIR / filename
        with open(path, 'wb') as f:
            f.write(raw)
        return f"/static/uploads/{filename}"
    except Exception as e:
        print(f"Snapshot save error: {e}")
        return ""

# Helper to build FireAlertResponse including extras
def _build_response(alert_obj, water_sources, ai, extras: dict) -> FireAlertResponse:
    return FireAlertResponse(
        id=alert_obj.id,
        latitude=alert_obj.latitude,
        longitude=alert_obj.longitude,
        timestamp=alert_obj.timestamp,
        severity=alert_obj.severity,
        status=alert_obj.status,
        water_sources=[
            WaterSourceResponse(
                id=ws.id,
                name=ws.name,
                type=ws.type,
                latitude=ws.latitude,
                longitude=ws.longitude,
                capacity_liters=ws.capacity_liters,
                distance_km=ws.distance_km
            ) for ws in water_sources
        ],
        ai=ai,
        temperature_c=extras.get('temperature_c'),
        snapshot_url=extras.get('snapshot_url'),
        notes=extras.get('notes'),
    )

@app.post("/api/alerts", response_model=FireAlertResponse)
async def create_alert(alert: FireAlertCreate, db: Session = Depends(get_db)):
    fire_alert = create_fire_alert(db, alert)
    water_sources = get_water_sources_nearby(db, fire_alert.latitude, fire_alert.longitude, radius_km=1.0)
    ai = build_ai_insights(db, fire_alert.latitude, fire_alert.longitude, fire_alert.severity)

    # Process snapshot if base64 is provided
    snapshot_url = alert.snapshot_url
    if alert.snapshot_base64 and not snapshot_url:
        snapshot_url = _save_snapshot_base64(alert.snapshot_base64)

    extras = {
        'temperature_c': alert.temperature_c,
        'snapshot_url': snapshot_url,
        'notes': alert.notes,
    }

    response = _build_response(fire_alert, water_sources, ai, extras)

    await manager.broadcast({
        "type": "fire_alert",
        "data": response.model_dump() if hasattr(response, 'model_dump') else response.dict()
    })
    return response

# Dedicated ingest route (same payload) for AVERT-Box devices
@app.post("/api/alerts/ingest", response_model=FireAlertResponse)
async def ingest_alert(alert: FireAlertCreate, db: Session = Depends(get_db)):
    # If sent coords are outside Bangladesh bounds, optionally adjust or reject
    # Bangladesh bbox approx: lat 20.5..26.7, lon 88.0..92.7
    if not (20.5 <= alert.latitude <= 26.7 and 88.0 <= alert.longitude <= 92.7):
        print("Warning: Incoming alert outside Bangladesh bbox")
    return await create_alert(alert, db)

@app.get("/api/alerts/{alert_id}", response_model=FireAlertResponse)
async def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = get_fire_alert(db, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    water_sources = get_water_sources_nearby(db, alert.latitude, alert.longitude, radius_km=1.0)
    ai = build_ai_insights(db, alert.latitude, alert.longitude, alert.severity)

    return FireAlertResponse(
        id=alert.id,
        latitude=alert.latitude,
        longitude=alert.longitude,
        timestamp=alert.timestamp,
        severity=alert.severity,
        status=alert.status,
        water_sources=[
            WaterSourceResponse(
                id=ws.id,
                name=ws.name,
                type=ws.type,
                latitude=ws.latitude,
                longitude=ws.longitude,
                capacity_liters=ws.capacity_liters,
                distance_km=ws.distance_km
            ) for ws in water_sources
        ],
        ai=ai
    )

@app.get("/api/alerts", response_model=List[FireAlertResponse])
async def get_all_alerts_api(db: Session = Depends(get_db)):
    alerts = get_all_active_alerts(db)
    results = []
    for alert in alerts:
        water_sources = get_water_sources_nearby(db, alert.latitude, alert.longitude, radius_km=1.0)
        ai = build_ai_insights(db, alert.latitude, alert.longitude, alert.severity)
        results.append(FireAlertResponse(
            id=alert.id,
            latitude=alert.latitude,
            longitude=alert.longitude,
            timestamp=alert.timestamp,
            severity=alert.severity,
            status=alert.status,
            water_sources=[
                WaterSourceResponse(
                    id=ws.id,
                    name=ws.name,
                    type=ws.type,
                    latitude=ws.latitude,
                    longitude=ws.longitude,
                    capacity_liters=ws.capacity_liters,
                    distance_km=ws.distance_km
                ) for ws in water_sources
            ],
            ai=ai
        ))
    return results

@app.get("/api/ai/risk")
async def ai_risk(latitude: float, longitude: float, severity: AlertSeverity = AlertSeverity.MEDIUM, db: Session = Depends(get_db)):
    ai = build_ai_insights(db, latitude, longitude, severity)
    return ai

@app.get("/api/water-sources/nearby")
async def get_nearby_water_sources(
    latitude: float,
    longitude: float,
    radius_km: float = 1.0,
    db: Session = Depends(get_db)
):
    water_sources = get_water_sources_nearby(db, latitude, longitude, radius_km)
    return [
        WaterSourceResponse(
            id=ws.id,
            name=ws.name,
            type=ws.type,
            latitude=ws.latitude,
            longitude=ws.longitude,
            capacity_liters=ws.capacity_liters,
            distance_km=ws.distance_km
        ) for ws in water_sources
    ]

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        db = SessionLocal()
        try:
            alerts = get_all_active_alerts(db)
            for alert in alerts:
                water_sources = get_water_sources_nearby(db, alert.latitude, alert.longitude, radius_km=1.0)
                ai = build_ai_insights(db, alert.latitude, alert.longitude, alert.severity)
                await websocket.send_json({
                    "type": "fire_alert",
                    "data": {
                        "id": alert.id,
                        "latitude": alert.latitude,
                        "longitude": alert.longitude,
                        "timestamp": alert.timestamp.isoformat(),
                        "severity": str(alert.severity.value),
                        "status": str(alert.status.value),
                        "water_sources": [
                            {
                                "id": ws.id,
                                "name": ws.name,
                                "type": ws.type,
                                "latitude": ws.latitude,
                                "longitude": ws.longitude,
                                "capacity_liters": ws.capacity_liters,
                                "distance_km": ws.distance_km
                            } for ws in water_sources
                        ],
                        "ai": {
                            "risk_score": ai.risk_score,
                            "risk_level": ai.risk_level,
                            "recommended_severity": str(ai.recommended_severity.value),
                            "rationale": ai.rationale
                        }
                    }
                })
        finally:
            db.close()
        while True:
            try:
                await websocket.receive_text()
                await websocket.send_json({"type": "ping", "message": "connected"})
            except WebSocketDisconnect:
                break
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket)

@app.post("/api/admin/clear-alerts")
async def admin_clear_alerts(db: Session = Depends(get_db)):
    from services import delete_all_alerts
    deleted = delete_all_alerts(db)
    # Broadcast a clear instruction so clients can clear UI
    await manager.broadcast({"type": "clear_alerts"})
    return {"deleted": deleted}

STATIC_DIR = BASE_DIR / "frontend" / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

