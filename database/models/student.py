"""
Student model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class Student(Base):
    """
    Student profile model.
    """
    __tablename__ = "students"

    student_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    student_number = Column(String(50), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    other_names = Column(String(100), nullable=True)
    programme_id = Column(BigInteger, ForeignKey("programmes.programme_id"), nullable=True)
    level_id = Column(BigInteger, ForeignKey("academic_levels.level_id"), nullable=True)
    admission_year = Column(Integer, nullable=True)
    current_level = Column(Integer, nullable=True)
    status = Column(String(50), default="Active", nullable=False)
    phone = Column(String(20), nullable=True)
    address = Column(String(255), nullable=True)
    photo_path = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="student")
    programme = relationship("Programme", back_populates="students")
    level = relationship("AcademicLevel", back_populates="students")
    course_registrations = relationship("CourseRegistration", back_populates="student", cascade="all, delete-orphan")
    academic_history = relationship("AcademicHistory", back_populates="student", cascade="all, delete-orphan")
    transcripts = relationship("Transcript", back_populates="student", cascade="all, delete-orphan")
    appeals = relationship("ResultAppeal", back_populates="student", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_students_status", "status"),
        Index("ix_students_programme", "programme_id"),
    )

    def __repr__(self) -> str:
        return f"<Student(student_id={self.student_id}, student_number='{self.student_number}', name='{self.first_name} {self.last_name}')>"

    @property
    def full_name(self) -> str:
        """Get the student's full name."""
        if self.other_names:
            return f"{self.first_name} {self.other_names} {self.last_name}"
        return f"{self.first_name} {self.last_name}"

    def is_active(self) -> bool:
        """Check if student is active."""
        return self.status == "Active"

    def is_graduated(self) -> bool:
        """Check if student has graduated."""
        return self.status == "Graduated"
