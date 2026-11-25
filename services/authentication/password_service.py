"""
Password hashing and verification service.
"""
from typing import Optional
import argon2
import bcrypt
from config.settings import (
    PASSWORD_HASH_ALGORITHM,
    ARGON2_TIME_COST,
    ARGON2_MEMORY_COST,
    ARGON2_PARALLELISM,
    BCRYPT_ROUNDS
)


class PasswordService:
    """
    Service for password hashing and verification.
    Supports Argon2 (preferred) and bcrypt (fallback).
    """

    def __init__(self):
        self.algorithm = PASSWORD_HASH_ALGORITHM.lower()
        self.argon2_hasher = argon2.PasswordHasher(
            time_cost=ARGON2_TIME_COST,
            memory_cost=ARGON2_MEMORY_COST,
            parallelism=ARGON2_PARALLELISM,
            hash_len=16,
            salt_len=16
        )

    def hash_password(self, password: str) -> str:
        """
        Hash a password using the configured algorithm.
        """
        if not password:
            raise ValueError("Password cannot be empty")

        if self.algorithm == "argon2":
            return self._hash_argon2(password)
        elif self.algorithm == "bcrypt":
            return self._hash_bcrypt(password)
        else:
            raise ValueError(f"Unsupported password hash algorithm: {self.algorithm}")

    def verify_password(self, password: str, hashed_password: str) -> bool:
        """
        Verify a password against a hashed password.
        """
        if not password or not hashed_password:
            return False

        # Try to detect which algorithm was used
        if hashed_password.startswith("$argon2"):
            return self._verify_argon2(password, hashed_password)
        elif hashed_password.startswith("$2b$") or hashed_password.startswith("$2a$"):
            return self._verify_bcrypt(password, hashed_password)
        else:
            # Default to configured algorithm
            if self.algorithm == "argon2":
                return self._verify_argon2(password, hashed_password)
            else:
                return self._verify_bcrypt(password, hashed_password)

    def _hash_argon2(self, password: str) -> str:
        """Hash password using Argon2."""
        try:
            return self.argon2_hasher.hash(password)
        except Exception as e:
            raise RuntimeError(f"Failed to hash password with Argon2: {e}")

    def _verify_argon2(self, password: str, hashed_password: str) -> bool:
        """Verify password using Argon2."""
        try:
            self.argon2_hasher.verify(hashed_password, password)
            return True
        except argon2.exceptions.VerifyMismatchError:
            return False
        except Exception as e:
            raise RuntimeError(f"Failed to verify password with Argon2: {e}")

    def _hash_bcrypt(self, password: str) -> str:
        """Hash password using bcrypt."""
        try:
            password_bytes = password.encode('utf-8')
            salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
            hashed = bcrypt.hashpw(password_bytes, salt)
            return hashed.decode('utf-8')
        except Exception as e:
            raise RuntimeError(f"Failed to hash password with bcrypt: {e}")

    def _verify_bcrypt(self, password: str, hashed_password: str) -> bool:
        """Verify password using bcrypt."""
        try:
            password_bytes = password.encode('utf-8')
            hashed_bytes = hashed_password.encode('utf-8')
            return bcrypt.checkpw(password_bytes, hashed_bytes)
        except Exception as e:
            raise RuntimeError(f"Failed to verify password with bcrypt: {e}")

    def is_strong_password(self, password: str) -> tuple[bool, Optional[str]]:
        """
        Check if a password meets strength requirements.
        Returns (is_strong, error_message).
        """
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"

        if not any(c.isupper() for c in password):
            return False, "Password must contain at least one uppercase letter"

        if not any(c.islower() for c in password):
            return False, "Password must contain at least one lowercase letter"

        if not any(c.isdigit() for c in password):
            return False, "Password must contain at least one digit"

        return True, None
