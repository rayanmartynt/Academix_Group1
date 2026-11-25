"""
User model for authentication and authorization.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Boolean, DateTime, Index
from sqlalchemy.orm import relationship
from config.database import Base


class User(Base):
    """
    User model for authentication and role-based access control.
    """
    __tablename__ = "users"

    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)  # Administrator, ExaminationOfficer, Lecturer, Student
    is_active = Column(Boolean, default=True, nullable=False)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    student = relationship("Student", back_populates="user", uselist=False, cascade="all, delete-orphan")
    lecturer = relationship("Lecturer", back_populates="user", uselist=False, cascade="all, delete-orphan")
    examination_officer = relationship("ExaminationOfficer", back_populates="user", uselist=False, cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    backup_records = relationship("BackupRecord", back_populates="created_by_user", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_users_role_active", "role", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<User(user_id={self.user_id}, username='{self.username}', role='{self.role}')>"

    def is_administrator(self) -> bool:
        """Check if user is an Administrator."""
        return self.role == "Administrator"

    def is_examination_officer(self) -> bool:
        """Check if user is an Examination Officer."""
        return self.role == "ExaminationOfficer"

    def is_lecturer(self) -> bool:
        """Check if user is a Lecturer."""
        return self.role == "Lecturer"

    def is_student(self) -> bool:
        """Check if user is a Student."""
        return self.role == "Student"

    def has_permission(self, permission: str) -> bool:
        """
        Check if user has a specific permission.
        This is a simplified check. In production, use a full RBAC system.
        """
        # Simplified permission matrix
        role_permissions = {
            "Administrator": [
                "manage_users", "manage_roles", "manage_students", "manage_lecturers",
                "manage_faculties", "manage_departments", "manage_programmes",
                "manage_courses", "manage_sessions", "manage_settings",
                "view_audit_logs", "manage_backups", "view_reports"
            ],
            "ExaminationOfficer": [
                "review_results", "approve_results", "publish_results",
                "manage_appeals", "generate_transcripts", "view_reports",
                "monitor_outstanding", "correct_results"
            ],
            "Lecturer": [
                "view_assigned_courses", "enter_scores", "submit_results",
                "view_student_roster", "configure_assessments"
            ],
            "Student": [
                "view_own_results", "view_gpa", "view_academic_history",
                "download_transcript", "submit_appeal"
            ]
        }
        return permission in role_permissions.get(self.role, [])
