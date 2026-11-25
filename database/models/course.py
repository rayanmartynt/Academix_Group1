"""
Course model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Integer, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from config.database import Base


class Course(Base):
    """
    Course model.
    """
    __tablename__ = "courses"

    course_id = Column(BigInteger, primary_key=True, autoincrement=True)
    course_code = Column(String(50), unique=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(String(1000), nullable=True)
    credit_units = Column(Integer, nullable=False)
    faculty_id = Column(BigInteger, ForeignKey("faculties.faculty_id"), nullable=False)
    department_id = Column(BigInteger, ForeignKey("departments.department_id"), nullable=False)
    programme_id = Column(BigInteger, ForeignKey("programmes.programme_id"), nullable=True)
    level_id = Column(BigInteger, ForeignKey("academic_levels.level_id"), nullable=True)
    status = Column(String(50), default="Active", nullable=False)  # Active, Inactive
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    faculty = relationship("Faculty", back_populates="courses")
    department = relationship("Department", back_populates="courses")
    programme = relationship("Programme", back_populates="courses")
    level = relationship("AcademicLevel", back_populates="courses")
    prerequisites = relationship("CoursePrerequisite", back_populates="course", cascade="all, delete-orphan", foreign_keys="[CoursePrerequisite.course_id]")
    prerequisite_for = relationship("CoursePrerequisite", back_populates="prerequisite_course", foreign_keys="[CoursePrerequisite.prerequisite_course_id]")
    lecturer_assignments = relationship("LecturerCourseAssignment", back_populates="course", cascade="all, delete-orphan")
    course_registrations = relationship("CourseRegistration", back_populates="course", cascade="all, delete-orphan")
    assessments = relationship("Assessment", back_populates="course", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_courses_status", "status"),
        Index("ix_courses_programme", "programme_id"),
    )

    def __repr__(self) -> str:
        return f"<Course(course_id={self.course_id}, code='{self.course_code}', title='{self.title}')>"
