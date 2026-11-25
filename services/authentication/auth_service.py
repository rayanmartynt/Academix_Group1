"""
Authentication service for login, logout, and session management.
"""
from datetime import datetime, timedelta
from typing import Optional, Dict
from sqlalchemy.orm import Session
from database.models.user import User
from repositories.user_repository import UserRepository
from services.authentication.password_service import PasswordService
from config.settings import SESSION_TIMEOUT_MINUTES, MAX_LOGIN_ATTEMPTS, LOGIN_LOCKOUT_MINUTES
import logging

logger = logging.getLogger(__name__)


class AuthenticationError(Exception):
    """Base exception for authentication errors."""
    pass


class InvalidCredentialsError(AuthenticationError):
    """Raised when username/email or password is invalid."""
    pass


class AccountInactiveError(AuthenticationError):
    """Raised when account is inactive."""
    pass


class AccountLockedError(AuthenticationError):
    """Raised when account is locked due to too many failed attempts."""
    pass


class SessionExpiredError(AuthenticationError):
    """Raised when session has expired."""
    pass


class AuthenticationService:
    """
    Service for authentication operations.
    """

    def __init__(self, session: Session):
        self.session = session
        self.user_repository = UserRepository(session)
        self.password_service = PasswordService()
        self.active_sessions: Dict[int, dict] = {}  # user_id -> session_data

    def login(self, identifier: str, password: str, ip_address: Optional[str] = None) -> User:
        """
        Authenticate a user with username/email and password.
        """
        user = self.user_repository.get_by_username_or_email(identifier)

        if not user:
            # Don't reveal whether account exists for security
            logger.warning(f"Failed login attempt for unknown identifier: {identifier}")
            raise InvalidCredentialsError("Invalid username or password")

        # Check if account is active
        if not user.is_active:
            logger.warning(f"Login attempt for inactive account: {user.username}")
            raise AccountInactiveError("Account is inactive")

        # Check if account is locked (simplified - in production, use database)
        session_data = self.active_sessions.get(user.user_id, {})
        if session_data.get("locked_until"):
            if datetime.utcnow() < session_data["locked_until"]:
                logger.warning(f"Login attempt for locked account: {user.username}")
                raise AccountLockedError("Account is temporarily locked due to too many failed attempts")
            else:
                # Lock expired, reset attempts
                session_data["failed_attempts"] = 0
                session_data["locked_until"] = None

        # Verify password
        if not self.password_service.verify_password(password, user.password_hash):
            # Increment failed attempts
            session_data["failed_attempts"] = session_data.get("failed_attempts", 0) + 1
            session_data["last_failed_at"] = datetime.utcnow()

            # Check if should lock
            if session_data["failed_attempts"] >= MAX_LOGIN_ATTEMPTS:
                lock_until = datetime.utcnow() + timedelta(minutes=LOGIN_LOCKOUT_MINUTES)
                session_data["locked_until"] = lock_until
                logger.warning(f"Account locked due to too many failed attempts: {user.username}")
                self.active_sessions[user.user_id] = session_data
                raise AccountLockedError(f"Account locked for {LOGIN_LOCKOUT_MINUTES} minutes due to too many failed attempts")

            self.active_sessions[user.user_id] = session_data
            logger.warning(f"Failed login attempt for user: {user.username}")
            raise InvalidCredentialsError("Invalid username or password")

        # Successful login - reset failed attempts
        session_data["failed_attempts"] = 0
        session_data["locked_until"] = None
        session_data["last_login"] = datetime.utcnow()
        session_data["ip_address"] = ip_address
        session_data["expires_at"] = datetime.utcnow() + timedelta(minutes=SESSION_TIMEOUT_MINUTES)
        self.active_sessions[user.user_id] = session_data

        # Update user's last login
        user.last_login = datetime.utcnow()
        self.user_repository.update(user)

        logger.info(f"Successful login for user: {user.username}")
        return user

    def logout(self, user_id: int) -> None:
        """
        Logout a user by clearing their session.
        """
        if user_id in self.active_sessions:
            del self.active_sessions[user_id]
        logger.info(f"Logout for user_id: {user_id}")

    def get_session(self, user_id: int) -> Optional[dict]:
        """
        Get session data for a user.
        """
        session_data = self.active_sessions.get(user_id)
        if not session_data:
            return None

        # Check if session expired
        if session_data.get("expires_at") and datetime.utcnow() > session_data["expires_at"]:
            self.logout(user_id)
            raise SessionExpiredError("Session has expired")

        return session_data

    def is_authenticated(self, user_id: int) -> bool:
        """
        Check if a user has an active, non-expired session.
        """
        try:
            self.get_session(user_id)
            return True
        except SessionExpiredError:
            return False

    def refresh_session(self, user_id: int) -> None:
        """
        Refresh a session timeout.
        """
        session_data = self.active_sessions.get(user_id)
        if session_data:
            session_data["expires_at"] = datetime.utcnow() + timedelta(minutes=SESSION_TIMEOUT_MINUTES)
            self.active_sessions[user_id] = session_data

    def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        """
        Change a user's password.
        """
        user = self.user_repository.get_by_id(user_id)
        if not user:
            return False

        # Verify old password
        if not self.password_service.verify_password(old_password, user.password_hash):
            raise InvalidCredentialsError("Current password is incorrect")

        # Validate new password strength
        is_strong, error_msg = self.password_service.is_strong_password(new_password)
        if not is_strong:
            raise ValueError(error_msg)

        # Hash and update password
        user.password_hash = self.password_service.hash_password(new_password)
        self.user_repository.update(user)

        # Invalidate all sessions for security
        if user_id in self.active_sessions:
            del self.active_sessions[user_id]

        logger.info(f"Password changed for user: {user.username}")
        return True

    def reset_password(self, user_id: int, new_password: str) -> bool:
        """
        Reset a user's password (admin action).
        """
        user = self.user_repository.get_by_id(user_id)
        if not user:
            return False

        # Validate new password strength
        is_strong, error_msg = self.password_service.is_strong_password(new_password)
        if not is_strong:
            raise ValueError(error_msg)

        # Hash and update password
        user.password_hash = self.password_service.hash_password(new_password)
        self.user_repository.update(user)

        # Invalidate all sessions for security
        if user_id in self.active_sessions:
            del self.active_sessions[user_id]

        logger.info(f"Password reset for user: {user.username}")
        return True
