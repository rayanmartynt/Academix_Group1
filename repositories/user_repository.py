"""
User repository for user-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from database.models.user import User
from repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """
    Repository for User model operations.
    """

    def __init__(self, session: Session):
        super().__init__(User, session)

    def get_by_username(self, username: str) -> Optional[User]:
        """Get a user by username."""
        return self.session.query(User).filter(User.username == username).first()

    def get_by_email(self, email: str) -> Optional[User]:
        """Get a user by email."""
        return self.session.query(User).filter(User.email == email).first()

    def get_by_username_or_email(self, identifier: str) -> Optional[User]:
        """Get a user by username or email."""
        return self.session.query(User).filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()

    def get_by_role(self, role: str, skip: int = 0, limit: int = 100) -> List[User]:
        """Get all users with a specific role."""
        return self.session.query(User).filter(User.role == role).offset(skip).limit(limit).all()

    def get_active_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """Get all active users."""
        return self.session.query(User).filter(User.is_active == True).offset(skip).limit(limit).all()

    def deactivate(self, user_id: int) -> Optional[User]:
        """Deactivate a user account."""
        user = self.get_by_id(user_id)
        if user:
            user.is_active = False
            return self.update(user)
        return None

    def activate(self, user_id: int) -> Optional[User]:
        """Activate a user account."""
        user = self.get_by_id(user_id)
        if user:
            user.is_active = True
            return self.update(user)
        return None

    def username_exists(self, username: str, exclude_id: Optional[int] = None) -> bool:
        """Check if username exists (optionally excluding a specific user)."""
        query = self.session.query(User).filter(User.username == username)
        if exclude_id:
            query = query.filter(User.user_id != exclude_id)
        return query.first() is not None

    def email_exists(self, email: str, exclude_id: Optional[int] = None) -> bool:
        """Check if email exists (optionally excluding a specific user)."""
        query = self.session.query(User).filter(User.email == email)
        if exclude_id:
            query = query.filter(User.user_id != exclude_id)
        return query.first() is not None
