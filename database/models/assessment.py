"""
Assessment model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Integer, Float, Date, DateTime, ForeignKey, Index, CheckConstraint
from sqlalchemy.orm import relationship
from config.database import Base


class Assessment(Base):
    """
    Assessment component model (Test, Assignment, Project, Final Exam, Practical, Quiz).
    NO Midterm assessment type.
    """
    __tablename__ = "assessments"

    assessment_id = Column(BigInteger, primary_key=True, autoincrement=True)
    course_id = Column(BigInteger, ForeignKey("courses.course_id"), nullable=False)
    session_id = Column(BigInteger, ForeignKey("academic_sessions.session_id"), nullable=False)
    semester_id = Column(BigInteger, ForeignKey("semesters.semester_id"), nullable=False)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # Test, Assignment, Project, Final Examination, Practical, Quiz
    max_score = Column(Integer, nullable=False)
    weight = Column(Float, nullable=False)  # Percentage weight (e.g., 20.0 for 20%)
    assessment_date = Column(Date, nullable=True)
    status = Column(String(50), default="Active", nullable=False)  # Active, Inactive
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    course = relationship("Course", back_populates="assessments")
    assessment_scores = relationship("AssessmentScore", back_populates="assessment", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("max_score > 0", name="ck_assessment_max_score_positive"),
        CheckConstraint("weight > 0", name="ck_assessment_weight_positive"),
        CheckConstraint("weight <= 100", name="ck_assessment_weight_max_100"),
        Index("ix_assessments_course", "course_id"),
        Index("ix_assessments_session", "session_id"),
    )

    def __repr__(self) -> str:
        return f"<Assessment(assessment_id={self.assessment_id}, name='{self.name}', type='{self.type}', weight={self.weight}%)>"
