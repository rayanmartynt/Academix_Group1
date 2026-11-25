"""
Result Submission model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from config.database import Base


class ResultSubmission(Base):
    """
    Result submission record.
    """
    __tablename__ = "result_submissions"

    submission_id = Column(BigInteger, primary_key=True, autoincrement=True)
    result_id = Column(BigInteger, ForeignKey("course_results.result_id"), nullable=False)
    submitted_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    comments = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    result = relationship("CourseResult", back_populates="submissions")

    def __repr__(self) -> str:
        return f"<ResultSubmission(submission_id={self.submission_id}, result_id={self.result_id}, submitted_at={self.submitted_at})>"
