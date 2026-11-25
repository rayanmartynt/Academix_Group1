"""
Database connection test script.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.database import check_connection, init_db, get_session
from config.settings import get_database_url, ensure_directories
from utils.logging_config import setup_logging
import logging

# Setup logging
logger = setup_logging()


def main():
    """
    Test database connection and initialization.
    """
    print("=" * 60)
    print("Academix Database Connection Test")
    print("=" * 60)

    # Ensure directories exist
    ensure_directories()
    print("✓ Directories ensured")

    # Test database connection
    print("\nTesting database connection...")
    try:
        connected = check_connection()
        if connected:
            print("✓ Database connection successful")
        else:
            print("✗ Database connection failed")
            return
    except Exception as e:
        print(f"✗ Database connection error: {e}")
        logger.error(f"Database connection test failed: {e}")
        return

    # Test database URL
    print(f"\nDatabase URL: {get_database_url()}")

    # Initialize database (create tables)
    print("\nInitializing database tables...")
    try:
        init_db()
        print("✓ Database tables created successfully")
    except Exception as e:
        print(f"✗ Error creating database tables: {e}")
        logger.error(f"Database initialization failed: {e}")
        return

    # Test session
    print("\nTesting database session...")
    try:
        with get_session() as session:
            # Try a simple query
            from sqlalchemy import text
            result = session.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✓ PostgreSQL version: {version}")
    except Exception as e:
        print(f"✗ Session test failed: {e}")
        logger.error(f"Session test failed: {e}")
        return

    print("\n" + "=" * 60)
    print("Database connection test PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    main()
