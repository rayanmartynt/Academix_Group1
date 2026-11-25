"""
Lecturer Course Assignment model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class LecturerCourseAssignment(Base):
    """
    Assignment of a lecturer to a course for a specific session and semester.
    """
    __tablename__ = "lecturer_course_assignments"

    assignment_id = Column(BigInteger, primary_key=True, autoincrement=True)
    lecturer_id = Column(BigInteger, ForeignKey("lecturers.lecturer_id"), nullable=False)
    course_id = Column(BigInteger, ForeignKey("courses.course_id"), nullable=False)
    session_id = Column(BigInteger, ForeignKey("academic_sessions.session_id"), nullable=False)
    semester_id = Column(BigInteger, ForeignKey("semesters.semester_id"), nullable=False)
    assigned_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    assigned_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    lecturer = relationship("Lecturer", back_populates="course_assignments")
    course = relationship("Course", back_populates="lecturer_assignments")

    __table_args__ = (
        Index("ix_lecturer_assignments_lecturer", "lecturer_id"),
        Index("ix_lecturer_assignments_course", "course_id"),
        Index("ix_lecturer_assignments_session", "session_id"),
    )

    def __repr__(self) -> str:
        return f"<LecturerCourseAssignment(assignment_id={self.assignment_id}, lecturer_id={self.lecturer_id}, course_id={self.course_id})>"
