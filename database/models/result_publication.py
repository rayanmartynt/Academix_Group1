"""
Result Publication model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from config.database import Base


class ResultPublication(Base):
    """
    Result publication record.
    """
    __tablename__ = "result_publications"

    publication_id = Column(BigInteger, primary_key=True, autoincrement=True)
    result_id = Column(BigInteger, ForeignKey("course_results.result_id"), nullable=False, unique=True)
    published_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=False)
    published_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    result = relationship("CourseResult", back_populates="publications")

    def __repr__(self) -> str:
        return f"<ResultPublication(publication_id={self.publication_id}, result_id={self.result_id}, published_at={self.published_at})>"
