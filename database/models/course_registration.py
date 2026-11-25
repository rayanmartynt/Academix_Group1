"""
Course Registration model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from config.database import Base


class CourseRegistration(Base):
    """
    Student course registration for a specific session and semester.
    """
    __tablename__ = "course_registrations"

    registration_id = Column(BigInteger, primary_key=True, autoincrement=True)
    student_id = Column(BigInteger, ForeignKey("students.student_id"), nullable=False)
    course_id = Column(BigInteger, ForeignKey("courses.course_id"), nullable=False)
    session_id = Column(BigInteger, ForeignKey("academic_sessions.session_id"), nullable=False)
    semester_id = Column(BigInteger, ForeignKey("semesters.semester_id"), nullable=False)
    registration_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(50), default="Registered", nullable=False)  # Registered, Dropped, Completed
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    student = relationship("Student", back_populates="course_registrations")
    course = relationship("Course", back_populates="course_registrations")
    assessment_scores = relationship("AssessmentScore", back_populates="registration", cascade="all, delete-orphan")
    course_result = relationship("CourseResult", back_populates="registration", uselist=False, cascade="all, delete-orphan")
    appeals = relationship("ResultAppeal", back_populates="registration", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("student_id", "course_id", "session_id", "semester_id", name="uq_course_registration"),
        Index("ix_course_registrations_student", "student_id"),
        Index("ix_course_registrations_course", "course_id"),
        Index("ix_course_registrations_session", "session_id"),
    )

    def __repr__(self) -> str:
        return f"<CourseRegistration(registration_id={self.registration_id}, student_id={self.student_id}, course_id={self.course_id})>"
