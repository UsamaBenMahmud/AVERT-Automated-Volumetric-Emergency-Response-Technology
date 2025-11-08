"""
Pydantic schemas for request/response validation
"""

from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
from models import AlertSeverity, AlertStatus, WaterSourceType

class AIInsights(BaseModel):
    risk_score: float
    risk_level: str
    recommended_severity: AlertSeverity
    rationale: str

class WaterSourceResponse(BaseModel):
    id: int
    name: str
    type: WaterSourceType
    latitude: float
    longitude: float
    capacity_liters: Optional[float]
    distance_km: Optional[float]
    
    class Config:
        from_attributes = True  # Pydantic v2

class FireAlertCreate(BaseModel):
    latitude: float
    longitude: float
    severity: AlertSeverity = AlertSeverity.MEDIUM
    device_id: Optional[str] = None
    # AVERT-Box extras
    temperature_c: Optional[float] = None
    snapshot_url: Optional[str] = None
    snapshot_base64: Optional[str] = None
    notes: Optional[str] = None

class FireAlertResponse(BaseModel):
    id: int
    latitude: float
    longitude: float
    timestamp: datetime
    severity: AlertSeverity
    status: AlertStatus
    water_sources: List[WaterSourceResponse] = []
    ai: Optional[AIInsights] = None
    # AVERT-Box extras (mirrored back to UI)
    temperature_c: Optional[float] = None
    snapshot_url: Optional[str] = None
    notes: Optional[str] = None
    
    class Config:
        from_attributes = True  # Pydantic v2

