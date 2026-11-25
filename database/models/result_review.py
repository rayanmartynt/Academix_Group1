"""
Result Review model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from config.database import Base


class ResultReview(Base):
    """
    Result review record by Examination Officer.
    """
    __tablename__ = "result_reviews"

    review_id = Column(BigInteger, primary_key=True, autoincrement=True)
    result_id = Column(BigInteger, ForeignKey("course_results.result_id"), nullable=False)
    reviewed_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=False)
    reviewed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(50), nullable=False)  # Approved, Rejected
    comments = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    result = relationship("CourseResult", back_populates="reviews")

    def __repr__(self) -> str:
        return f"<ResultReview(review_id={self.review_id}, status='{self.status}', reviewed_at={self.reviewed_at})>"

    def is_approved(self) -> bool:
        """Check if review resulted in approval."""
        return self.status == "Approved"

    def is_rejected(self) -> bool:
        """Check if review resulted in rejection."""
        return self.status == "Rejected"
