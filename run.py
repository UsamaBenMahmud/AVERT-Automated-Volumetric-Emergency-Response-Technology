"""
Quick start script for AVERT Central Response Platform
"""

import uvicorn
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def check_requirements():
    """Check if required packages are installed"""
    try:
        import fastapi
        import sqlalchemy
        import geoalchemy2
        return True
    except ImportError as e:
        print(f"\n❌ Error: Missing required package: {e.name}")
        print("\n📦 Please install dependencies first:")
        print("   pip install -r requirements.txt")
        print("\n💡 For detailed setup instructions, see BEGINNER_GUIDE.md\n")
        return False

def check_database_url():
    """Check if database URL is set"""
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("\n💡 Using default database connection (Docker PostgreSQL)")
        print("   Connection: postgresql://postgres:postgres@localhost:5432/avert_db")
        print("   Make sure Docker PostgreSQL is running: docker-compose up -d\n")
        return False
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("🔥 AVERT Central Response Platform")
    print("=" * 60)
    
    # Check requirements
    if not check_requirements():
        sys.exit(1)
    
    # Check database URL (warning only, not blocking)
    check_database_url()
    
    print("\n✅ Starting server...")
    print("\n📍 URLs:")
    print("   🌐 Dashboard:  http://localhost:8000")
    print("   📡 API:        http://localhost:8000/api")
    print("   📚 API Docs:   http://localhost:8000/docs")
    print("\n💡 Press CTRL+C to stop the server\n")
    print("=" * 60)
    print()
    
    try:
        uvicorn.run(
            "backend.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped. Goodbye!")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        print("\n💡 Troubleshooting:")
        print("   1. Make sure PostgreSQL is running")
        print("   2. Check database connection settings")
        print("   3. See BEGINNER_GUIDE.md for detailed help\n")
        sys.exit(1)

