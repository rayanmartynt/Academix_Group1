"""
Result Appeal model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class ResultAppeal(Base):
    """
    Result appeal submitted by a student.
    """
    __tablename__ = "result_appeals"

    appeal_id = Column(BigInteger, primary_key=True, autoincrement=True)
    student_id = Column(BigInteger, ForeignKey("students.student_id"), nullable=False)
    course_id = Column(BigInteger, ForeignKey("courses.course_id"), nullable=False)
    registration_id = Column(BigInteger, ForeignKey("course_registrations.registration_id"), nullable=False)
    session_id = Column(BigInteger, ForeignKey("academic_sessions.session_id"), nullable=False)
    semester_id = Column(BigInteger, ForeignKey("semesters.semester_id"), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(String(2000), nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(50), default="Submitted", nullable=False)  # Submitted, Under Review, Awaiting Lecturer, Resolved, Rejected
    assigned_reviewer = Column(BigInteger, ForeignKey("users.user_id"), nullable=True)
    lecturer_response = Column(String(2000), nullable=True)
    examiner_comments = Column(String(2000), nullable=True)
    resolution = Column(String(2000), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    student = relationship("Student", back_populates="appeals")
    registration = relationship("CourseRegistration", back_populates="appeals")

    __table_args__ = (
        Index("ix_result_appeals_student", "student_id"),
        Index("ix_result_appeals_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<ResultAppeal(appeal_id={self.appeal_id}, status='{self.status}', category='{self.category}')>"

    def is_resolved(self) -> bool:
        """Check if appeal is resolved."""
        return self.status == "Resolved"

    def is_pending(self) -> bool:
        """Check if appeal is pending resolution."""
        return self.status in ["Submitted", "Under Review", "Awaiting Lecturer"]
