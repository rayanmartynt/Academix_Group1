"""
Faculty model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from config.database import Base


class Faculty(Base):
    """
    Faculty model.
    """
    __tablename__ = "faculties"

    faculty_id = Column(BigInteger, primary_key=True, autoincrement=True)
    institution_id = Column(BigInteger, ForeignKey("institutions.institution_id"), nullable=False)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=False)
    dean_id = Column(BigInteger, ForeignKey("lecturers.lecturer_id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    institution = relationship("Institution", back_populates="faculties")
    dean = relationship("Lecturer", foreign_keys=[dean_id])
    departments = relationship("Department", back_populates="faculty", cascade="all, delete-orphan")
    courses = relationship("Course", back_populates="faculty", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("institution_id", "code", name="uq_faculty_code"),
        Index("ix_faculties_institution", "institution_id"),
    )

    def __repr__(self) -> str:
        return f"<Faculty(faculty_id={self.faculty_id}, name='{self.name}', code='{self.code}')>"
