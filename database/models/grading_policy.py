"""
Grading Policy model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Date, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class GradingPolicy(Base):
    """
    Grading policy for an institution.
    Defines grade boundaries and grade points.
    """
    __tablename__ = "grading_policies"

    policy_id = Column(BigInteger, primary_key=True, autoincrement=True)
    institution_id = Column(BigInteger, ForeignKey("institutions.institution_id"), nullable=False)
    name = Column(String(255), nullable=False)
    is_current = Column(Boolean, default=False, nullable=False)
    effective_from = Column(Date, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    institution = relationship("Institution", back_populates="grading_policies")
    grade_definitions = relationship("GradeDefinition", back_populates="policy", cascade="all, delete-orphan")
    course_results = relationship("CourseResult", back_populates="policy")

    __table_args__ = (
        Index("ix_grading_policies_institution", "institution_id"),
    )

    def __repr__(self) -> str:
        return f"<GradingPolicy(policy_id={self.policy_id}, name='{self.name}', is_current={self.is_current})>"
