"""
SQLAlchemy database models with PostGIS support
"""

from sqlalchemy import Column, Integer, Float, String, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from geoalchemy2 import Geometry
import enum
from database import Base

class AlertSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertStatus(str, enum.Enum):
    ACTIVE = "active"
    INVESTIGATING = "investigating"
    CONTAINED = "contained"
    RESOLVED = "resolved"

class WaterSourceType(str, enum.Enum):
    HYDRANT = "hydrant"
    BUILDING_RESERVOIR = "building_reservoir"
    LAKE = "lake"
    POND = "pond"
    PRIVATE_TANKER = "private_tanker"

class FireAlert(Base):
    __tablename__ = "fire_alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location = Column(Geometry('POINT', srid=4326), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    severity = Column(Enum(AlertSeverity), default=AlertSeverity.MEDIUM, nullable=False)
    status = Column(Enum(AlertStatus), default=AlertStatus.ACTIVE, nullable=False)
    device_id = Column(String, nullable=True)  # AVERT-Box identifier
    
    def __repr__(self):
        return f"<FireAlert(id={self.id}, lat={self.latitude}, lon={self.longitude})>"

class WaterSource(Base):
    __tablename__ = "water_sources"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    type = Column(Enum(WaterSourceType), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location = Column(Geometry('POINT', srid=4326), nullable=False)
    capacity_liters = Column(Float, nullable=True)  # Capacity in liters
    distance_km = Column(Float, nullable=True)  # Calculated distance from fire
    
    def __repr__(self):
        return f"<WaterSource(id={self.id}, name={self.name}, type={self.type})>"

