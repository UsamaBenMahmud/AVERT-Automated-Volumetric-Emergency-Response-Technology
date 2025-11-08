"""
Database configuration and session management
"""

from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
import time

# Database URL - defaults to Docker PostgreSQL with PostGIS
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/avert_db"
)

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def enable_postgis():
    """Enable PostGIS extension if not already enabled"""
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
            conn.commit()
            print("✅ PostGIS extension enabled")
    except Exception as e:
        print(f"⚠️  PostGIS extension check: {e}")
        # Don't fail if PostGIS already exists or can't connect yet

def wait_for_database(max_retries=30, delay=2):
    """Wait for database to be available"""
    print("🔍 Checking database connection...")
    for i in range(max_retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                print("✅ Database connection successful!")
                return True
        except Exception as e:
            if i < max_retries - 1:
                print(f"⏳ Waiting for database... ({i+1}/{max_retries})")
                time.sleep(delay)
            else:
                print(f"❌ Could not connect to database: {e}")
                print("💡 Make sure Docker PostgreSQL is running: docker-compose up -d")
                return False
    return False

def init_db():
    """Initialize database tables and PostGIS extension"""
    print("\n📊 Initializing database...")
    
    # Wait for database to be ready (important for Docker)
    if not wait_for_database():
        print("⚠️  Database not available. Tables will be created when database is ready.")
        return
    
    # Enable PostGIS
    enable_postgis()
    
    # Create tables
    from models import FireAlert, WaterSource
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created")

