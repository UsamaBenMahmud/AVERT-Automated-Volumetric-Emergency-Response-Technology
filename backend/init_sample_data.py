"""
Initialize sample water sources for testing
Run this script to populate the database with sample water sources
"""

from sqlalchemy.orm import Session
from database import SessionLocal, init_db, wait_for_database
from models import WaterSource
from sqlalchemy import func, text
import time

def create_sample_water_sources():
    """Create sample water sources for testing"""
    print("\n💧 Creating sample water sources...")
    
    # Wait for database
    if not wait_for_database():
        print("❌ Cannot connect to database. Please start Docker: docker-compose up -d")
        return
    
    db: Session = SessionLocal()
    
    try:
        # Sample water sources - Jashore, Bangladesh area
        sample_sources = [
            {
                "name": "Main Hydrant #1 - Jashore City",
                "type": "hydrant",
                "latitude": 23.1667,
                "longitude": 89.2167,
                "capacity_liters": 50000
            },
            {
                "name": "Building Reservoir - Jashore Tower",
                "type": "building_reservoir",
                "latitude": 23.1677,
                "longitude": 89.2177,
                "capacity_liters": 200000
            },
            {
                "name": "Jashore Community Lake",
                "type": "lake",
                "latitude": 23.1657,
                "longitude": 89.2157,
                "capacity_liters": 5000000
            },
            {
                "name": "City Park Pond",
                "type": "pond",
                "latitude": 23.1687,
                "longitude": 89.2187,
                "capacity_liters": 100000
            },
            {
                "name": "Private Tanker #1 - Jashore",
                "type": "private_tanker",
                "latitude": 23.1647,
                "longitude": 89.2147,
                "capacity_liters": 15000
            },
            {
                "name": "Hydrant #2 - Jashore Industrial Area",
                "type": "hydrant",
                "latitude": 23.1697,
                "longitude": 89.2197,
                "capacity_liters": 75000
            },
        ]
        
        created_count = 0
        for source_data in sample_sources:
            # Check if source already exists
            existing = db.query(WaterSource).filter(
                WaterSource.name == source_data["name"]
            ).first()
            
            if existing:
                print(f"   ⏭️  '{source_data['name']}' already exists, skipping...")
                continue
            
            # Create PostGIS POINT geometry
            point = f"POINT({source_data['longitude']} {source_data['latitude']})"
            
            water_source = WaterSource(
                name=source_data["name"],
                type=source_data["type"],
                latitude=source_data["latitude"],
                longitude=source_data["longitude"],
                location=func.ST_GeomFromText(point, 4326),
                capacity_liters=source_data["capacity_liters"]
            )
            
            db.add(water_source)
            created_count += 1
            print(f"   ✅ Created: {source_data['name']}")
        
        db.commit()
        print(f"\n✅ Successfully created {created_count} new water sources!")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error creating sample data: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    print("=" * 60)
    print("🔥 AVERT - Database Initialization")
    print("=" * 60)
    
    # Initialize database (creates tables and enables PostGIS)
    init_db()
    
    # Create sample water sources
    create_sample_water_sources()
    
    print("\n" + "=" * 60)
    print("✅ Database setup complete! You can now run: python run.py")
    print("=" * 60)

