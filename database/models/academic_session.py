"""
Academic Session model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Date, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class AcademicSession(Base):
    """
    Academic Session model (e.g., 2025/2026).
    """
    __tablename__ = "academic_sessions"

    session_id = Column(BigInteger, primary_key=True, autoincrement=True)
    institution_id = Column(BigInteger, ForeignKey("institutions.institution_id"), nullable=False)
    name = Column(String(50), nullable=False)  # e.g., "2025/2026"
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    is_current = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    institution = relationship("Institution", back_populates="academic_sessions")
    semesters = relationship("Semester", back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_academic_sessions_institution", "institution_id"),
    )

    def __repr__(self) -> str:
        return f"<AcademicSession(session_id={self.session_id}, name='{self.name}', is_current={self.is_current})>"
