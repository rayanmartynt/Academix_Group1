"""
Initialize the database by creating all tables.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.database import init_db, engine
from config.settings import ensure_directories
from utils.logging_config import setup_logging
from sqlalchemy import inspect
import logging

# Setup logging
logger = setup_logging()


def main():
    """
    Initialize the database.
    """
    print("=" * 60)
    print("Academix Database Initialization")
    print("=" * 60)

    # Ensure directories exist
    ensure_directories()
    print("✓ Directories ensured")

    # Check existing tables
    try:
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        if existing_tables:
            print(f"\nFound {len(existing_tables)} existing tables:")
            for table in existing_tables:
                print(f"  - {table}")
            print("\nDropping existing tables...")
            from config.database import drop_db
            drop_db()
            print("✓ Existing tables dropped")
        else:
            print("\nNo existing tables found")
    except Exception as e:
        print(f"✗ Error checking tables: {e}")
        return

    # Create tables
    print("\nCreating database tables...")
    try:
        init_db()
        print("✓ Database tables created successfully")

        # Verify tables
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"\nCreated {len(tables)} tables:")
        for table in sorted(tables):
            print(f"  - {table}")

    except Exception as e:
        print(f"✗ Error creating tables: {e}")
        logger.error(f"Database initialization failed: {e}")
        return

    print("\n" + "=" * 60)
    print("Database initialization PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    main()
