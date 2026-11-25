"""
Department model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from config.database import Base


class Department(Base):
    """
    Department model.
    """
    __tablename__ = "departments"

    department_id = Column(BigInteger, primary_key=True, autoincrement=True)
    faculty_id = Column(BigInteger, ForeignKey("faculties.faculty_id"), nullable=False)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=False)
    head_id = Column(BigInteger, ForeignKey("lecturers.lecturer_id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    faculty = relationship("Faculty", back_populates="departments")
    head = relationship("Lecturer", foreign_keys=[head_id])
    programmes = relationship("Programme", back_populates="department", cascade="all, delete-orphan")
    courses = relationship("Course", back_populates="department", cascade="all, delete-orphan")
    lecturers = relationship("Lecturer", back_populates="department", foreign_keys="Lecturer.department_id")
    examination_officers = relationship("ExaminationOfficer", back_populates="department", foreign_keys="ExaminationOfficer.department_id")

    __table_args__ = (
        UniqueConstraint("faculty_id", "code", name="uq_department_code"),
        Index("ix_departments_faculty", "faculty_id"),
    )

    def __repr__(self) -> str:
        return f"<Department(department_id={self.department_id}, name='{self.name}', code='{self.code}')>"
