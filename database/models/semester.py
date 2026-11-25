"""
Semester model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Integer, Date, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class Semester(Base):
    """
    Semester model (e.g., First, Second, Third).
    """
    __tablename__ = "semesters"

    semester_id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, ForeignKey("academic_sessions.session_id"), nullable=False)
    name = Column(String(50), nullable=False)  # e.g., "First", "Second"
    number = Column(Integer, nullable=False)  # 1, 2, 3, etc.
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    is_current = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    session = relationship("AcademicSession", back_populates="semesters")

    def __repr__(self) -> str:
        return f"<Semester(semester_id={self.semester_id}, name='{self.name}', number={self.number}, is_current={self.is_current})>"
