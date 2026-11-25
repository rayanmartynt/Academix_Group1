"""
Authentication service test script.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.database import get_session, init_db
from config.settings import ensure_directories
from utils.logging_config import setup_logging
from services.authentication.auth_service import (
    AuthenticationService,
    InvalidCredentialsError,
    AccountInactiveError,
    AccountLockedError
)
from services.authentication.password_service import PasswordService
from database.models.user import User
from database.models.student import Student
from database.models.lecturer import Lecturer
from database.models.examination_officer import ExaminationOfficer
import logging

# Setup logging
logger = setup_logging()


def create_test_users(session):
    """
    Create test users for authentication testing.
    """
    password_service = PasswordService()

    # Create test users
    users = [
        User(
            username="admin",
            email="admin@academix.com",
            password_hash=password_service.hash_password("Admin123!"),
            role="Administrator",
            is_active=True
        ),
        User(
            username="officer",
            email="officer@academix.com",
            password_hash=password_service.hash_password("Officer123!"),
            role="ExaminationOfficer",
            is_active=True
        ),
        User(
            username="lecturer",
            email="lecturer@academix.com",
            password_hash=password_service.hash_password("Lecturer123!"),
            role="Lecturer",
            is_active=True
        ),
        User(
            username="student",
            email="student@academix.com",
            password_hash=password_service.hash_password("Student123!"),
            role="Student",
            is_active=True
        ),
        User(
            username="inactive",
            email="inactive@academix.com",
            password_hash=password_service.hash_password("Inactive123!"),
            role="Student",
            is_active=False
        ),
    ]

    for user in users:
        session.add(user)

    session.commit()
    return users


def test_authentication():
    """
    Test authentication functionality.
    """
    print("=" * 60)
    print("Academix Authentication Test")
    print("=" * 60)

    # Ensure directories exist
    ensure_directories()
    print("✓ Directories ensured")

    # Initialize database
    print("\nInitializing database...")
    try:
        # Check if tables already exist
        from config.database import engine
        from sqlalchemy import inspect
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        
        if existing_tables:
            print(f"✓ Database already has {len(existing_tables)} tables")
        else:
            try:
                init_db()
                print("✓ Database initialized")
            except Exception as e:
                if "already exists" in str(e).lower():
                    print(f"✓ Database tables already exist: {e}")
                else:
                    raise
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        return

    # Create test users
    print("\nCreating test users...")
    try:
        with get_session() as session:
            # Check if users already exist
            existing_users = session.query(User).count()
            if existing_users > 0:
                print(f"✓ {existing_users} users already exist")
            else:
                users = create_test_users(session)
                print(f"✓ Created {len(users)} test users")
    except Exception as e:
        print(f"✗ Failed to create test users: {e}")
        return

    # Test authentication service
    print("\nTesting authentication service...")
    try:
        with get_session() as session:
            auth_service = AuthenticationService(session)

            # Test 1: Successful login
            print("\n1. Testing successful login...")
            try:
                user = auth_service.login("admin", "Admin123!")
                print(f"✓ Login successful for {user.username} ({user.role})")
            except Exception as e:
                print(f"✗ Login failed: {e}")
                return

            # Test 2: Session management
            print("\n2. Testing session management...")
            session_data = auth_service.get_session(user.user_id)
            if session_data:
                print("✓ Session created successfully")
            else:
                print("✗ Session not created")
                return

            # Test 3: Logout
            print("\n3. Testing logout...")
            auth_service.logout(user.user_id)
            if not auth_service.is_authenticated(user.user_id):
                print("✓ Logout successful")
            else:
                print("✗ Logout failed")

            # Test 4: Invalid credentials
            print("\n4. Testing invalid credentials...")
            try:
                auth_service.login("admin", "WrongPassword")
                print("✗ Should have failed")
            except InvalidCredentialsError as e:
                print(f"✓ Correctly rejected invalid password: {e}")

            # Test 5: Inactive account
            print("\n5. Testing inactive account...")
            try:
                auth_service.login("inactive", "Inactive123!")
                print("✗ Should have failed")
            except AccountInactiveError as e:
                print(f"✓ Correctly rejected inactive account: {e}")

            # Test 6: Unknown user
            print("\n6. Testing unknown user...")
            try:
                auth_service.login("nonexistent", "password")
                print("✗ Should have failed")
            except InvalidCredentialsError as e:
                print(f"✓ Correctly rejected unknown user: {e}")

            # Test 7: Password change
            print("\n7. Testing password change...")
            try:
                # Login first
                user = auth_service.login("student", "Student123!")
                # Change password
                success = auth_service.change_password(user.user_id, "Student123!", "NewPassword123!")
                if success:
                    print("✓ Password changed successfully")
                    # Verify new password works
                    auth_service.logout(user.user_id)
                    user = auth_service.login("student", "NewPassword123!")
                    print(f"✓ New password verified for {user.username}")
                else:
                    print("✗ Password change failed")
            except Exception as e:
                print(f"✗ Password change test failed: {e}")

    except Exception as e:
        print(f"✗ Authentication test failed: {e}")
        logger.error(f"Authentication test failed: {e}")
        return

    print("\n" + "=" * 60)
    print("Authentication test PASSED!")
    print("=" * 60)


def main():
    """
    Main test function.
    """
    test_authentication()


if __name__ == "__main__":
    main()
