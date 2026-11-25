"""
Course Result model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, Integer, String, Float, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class CourseResult(Base):
    """
    Course result for a student registration.
    """
    __tablename__ = "course_results"

    result_id = Column(BigInteger, primary_key=True, autoincrement=True)
    registration_id = Column(BigInteger, ForeignKey("course_registrations.registration_id"), nullable=False, unique=True)
    session_id = Column(BigInteger, ForeignKey("academic_sessions.session_id"), nullable=False)
    semester_id = Column(BigInteger, ForeignKey("semesters.semester_id"), nullable=False)
    total_score = Column(Float, nullable=True)  # Weighted total score
    grade_symbol = Column(String(5), nullable=True)  # A+, A, A-, B+, B, B-, C+, C, C-, F
    grade_points = Column(Float, nullable=True)
    credit_units = Column(Integer, nullable=True)
    policy_id = Column(BigInteger, ForeignKey("grading_policies.policy_id"), nullable=True)
    status = Column(String(50), default="Draft", nullable=False)  # Draft, Submitted, Under Review, Rejected, Approved, Published
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    registration = relationship("CourseRegistration", back_populates="course_result")
    policy = relationship("GradingPolicy", back_populates="course_results")
    submissions = relationship("ResultSubmission", back_populates="result", cascade="all, delete-orphan")
    reviews = relationship("ResultReview", back_populates="result", cascade="all, delete-orphan")
    publications = relationship("ResultPublication", back_populates="result", uselist=False, cascade="all, delete-orphan")
    corrections = relationship("ResultCorrection", back_populates="result", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_course_results_session", "session_id"),
        Index("ix_course_results_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<CourseResult(result_id={self.result_id}, grade='{self.grade_symbol}', status='{self.status}')>"

    def is_published(self) -> bool:
        """Check if result is published."""
        return self.status == "Published"

    def is_approved(self) -> bool:
        """Check if result is approved."""
        return self.status == "Approved"

    def is_draft(self) -> bool:
        """Check if result is in draft status."""
        return self.status == "Draft"

    def is_submitted(self) -> bool:
        """Check if result is submitted."""
        return self.status in ["Submitted", "Under Review", "Rejected", "Approved", "Published"]
