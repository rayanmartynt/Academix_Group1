"""
Institution model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime
from sqlalchemy.orm import relationship
from config.database import Base


class Institution(Base):
    """
    Institution model for multi-tenant support (currently single institution).
    """
    __tablename__ = "institutions"

    institution_id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    address = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    logo_path = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    faculties = relationship("Faculty", back_populates="institution", cascade="all, delete-orphan")
    academic_sessions = relationship("AcademicSession", back_populates="institution", cascade="all, delete-orphan")
    grading_policies = relationship("GradingPolicy", back_populates="institution", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Institution(institution_id={self.institution_id}, name='{self.name}', code='{self.code}')>"
