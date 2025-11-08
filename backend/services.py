"""
Business logic services for fire alerts and water sources
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, text
from geoalchemy2 import functions as gf
from models import FireAlert, WaterSource, AlertStatus
from schemas import FireAlertCreate
from datetime import datetime
from typing import Optional

def create_fire_alert(db: Session, alert: FireAlertCreate) -> FireAlert:
    """Create a new fire alert with PostGIS geometry"""
    # Create PostGIS POINT geometry
    point = f"POINT({alert.longitude} {alert.latitude})"
    
    fire_alert = FireAlert(
        latitude=alert.latitude,
        longitude=alert.longitude,
        location=func.ST_GeomFromText(point, 4326),
        severity=alert.severity,
        status=AlertStatus.ACTIVE,
        device_id=alert.device_id
    )
    
    db.add(fire_alert)
    db.commit()
    db.refresh(fire_alert)
    return fire_alert

def get_fire_alert(db: Session, alert_id: int) -> FireAlert:
    """Get a fire alert by ID"""
    return db.query(FireAlert).filter(FireAlert.id == alert_id).first()

def get_all_active_alerts(db: Session) -> list[FireAlert]:
    """Get all active fire alerts"""
    return db.query(FireAlert).filter(
        FireAlert.status.in_([AlertStatus.ACTIVE, AlertStatus.INVESTIGATING])
    ).order_by(FireAlert.timestamp.desc()).all()

def get_water_sources_nearby(
    db: Session,
    latitude: float,
    longitude: float,
    radius_km: float = 1.0
) -> list[WaterSource]:
    """
    Get all water sources within specified radius using PostGIS spatial queries.
    Returns sources with calculated distance.
    """
    fire_point = func.ST_GeomFromText(f'POINT({longitude} {latitude})', 4326)
    radius_meters = radius_km * 1000
    
    query = db.query(
        WaterSource,
        func.ST_Distance(
            func.ST_GeogFromWKB(WaterSource.location),
            func.ST_GeogFromWKB(fire_point)
        ).label('distance_meters')
    ).filter(
        func.ST_DWithin(
            func.ST_GeogFromWKB(WaterSource.location),
            func.ST_GeogFromWKB(fire_point),
            radius_meters
        )
    ).order_by('distance_meters')
    
    results = query.all()
    
    water_sources = []
    for source, distance_meters in results:
        source.distance_km = distance_meters / 1000.0
        water_sources.append(source)
    
    return water_sources


def get_nearest_water_distance_km(
    db: Session,
    latitude: float,
    longitude: float,
    radius_km: float = 1.0
) -> Optional[float]:
    """Return the nearest water source distance in km within radius, else None."""
    fire_point = func.ST_GeomFromText(f'POINT({longitude} {latitude})', 4326)
    q = db.query(
        func.ST_Distance(
            func.ST_GeogFromWKB(WaterSource.location),
            func.ST_GeogFromWKB(fire_point)
        ).label('distance_meters')
    ).order_by('distance_meters').limit(1)
    row = q.first()
    if row and row[0] is not None:
        return row[0] / 1000.0
    return None


def delete_all_alerts(db: Session) -> int:
    """Delete all fire alerts. Returns number of rows deleted."""
    count = db.query(FireAlert).delete()
    db.commit()
    return count

