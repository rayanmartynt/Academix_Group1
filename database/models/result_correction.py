"""
Result Correction model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, Float, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from config.database import Base


class ResultCorrection(Base):
    """
    Result correction record for post-publication changes.
    """
    __tablename__ = "result_corrections"

    correction_id = Column(BigInteger, primary_key=True, autoincrement=True)
    result_id = Column(BigInteger, ForeignKey("course_results.result_id"), nullable=False)
    original_total_score = Column(Float, nullable=True)
    original_grade = Column(String(5), nullable=True)
    new_total_score = Column(Float, nullable=True)
    new_grade = Column(String(5), nullable=True)
    reason = Column(String(1000), nullable=False)
    corrected_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=False)
    corrected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    authorized_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    result = relationship("CourseResult", back_populates="corrections")

    def __repr__(self) -> str:
        return f"<ResultCorrection(correction_id={self.correction_id}, original='{self.original_grade}', new='{self.new_grade}')>"
