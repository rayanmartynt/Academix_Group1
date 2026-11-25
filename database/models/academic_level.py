"""
Academic Level model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Integer, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from config.database import Base


class AcademicLevel(Base):
    """
    Academic Level model (e.g., 100, 200, 300, 400, 500).
    """
    __tablename__ = "academic_levels"

    level_id = Column(BigInteger, primary_key=True, autoincrement=True)
    programme_id = Column(BigInteger, ForeignKey("programmes.programme_id"), nullable=False)
    level_number = Column(Integer, nullable=False)  # 100, 200, 300, etc.
    name = Column(String(50), nullable=False)  # Year 1, Year 2, etc.
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    programme = relationship("Programme", back_populates="academic_levels")
    students = relationship("Student", back_populates="level")
    courses = relationship("Course", back_populates="level")

    __table_args__ = (
        UniqueConstraint("programme_id", "level_number", name="uq_programme_level"),
        Index("ix_academic_levels_programme", "programme_id"),
    )

    def __repr__(self) -> str:
        return f"<AcademicLevel(level_id={self.level_id}, level_number={self.level_number}, name='{self.name}')>"
