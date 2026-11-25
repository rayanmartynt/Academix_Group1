"""
Academic History model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Float, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class AcademicHistory(Base):
    """
    Academic history record for a student per semester.
    """
    __tablename__ = "academic_history"

    history_id = Column(BigInteger, primary_key=True, autoincrement=True)
    student_id = Column(BigInteger, ForeignKey("students.student_id"), nullable=False)
    session_id = Column(BigInteger, ForeignKey("academic_sessions.session_id"), nullable=False)
    semester_id = Column(BigInteger, ForeignKey("semesters.semester_id"), nullable=False)
    semester_gpa = Column(Float, nullable=True)
    cumulative_gpa = Column(Float, nullable=True)
    academic_standing = Column(String(50), nullable=True)  # Good Standing, Probation, Suspension, Warning
    total_credit_units = Column(Integer, nullable=True)
    passed_credit_units = Column(Integer, nullable=True)
    failed_credit_units = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    student = relationship("Student", back_populates="academic_history")

    __table_args__ = (
        Index("ix_academic_history_student", "student_id"),
        Index("ix_academic_history_session", "session_id"),
    )

    def __repr__(self) -> str:
        return f"<AcademicHistory(history_id={self.history_id}, semester_gpa={self.semester_gpa}, cumulative_gpa={self.cumulative_gpa})>"
