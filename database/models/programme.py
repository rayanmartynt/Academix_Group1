"""
Programme model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Integer, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from config.database import Base


class Programme(Base):
    """
    Programme (degree/course of study) model.
    """
    __tablename__ = "programmes"

    programme_id = Column(BigInteger, primary_key=True, autoincrement=True)
    department_id = Column(BigInteger, ForeignKey("departments.department_id"), nullable=False)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=False)
    duration_years = Column(Integer, nullable=False, default=4)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    department = relationship("Department", back_populates="programmes")
    students = relationship("Student", back_populates="programme")
    courses = relationship("Course", back_populates="programme")
    academic_levels = relationship("AcademicLevel", back_populates="programme", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("department_id", "code", name="uq_programme_code"),
        Index("ix_programmes_department", "department_id"),
    )

    def __repr__(self) -> str:
        return f"<Programme(programme_id={self.programme_id}, name='{self.name}', code='{self.code}')>"
