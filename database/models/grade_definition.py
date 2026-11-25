"""
Grade Definition model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Integer, Float, Boolean, DateTime, ForeignKey, UniqueConstraint, Index, CheckConstraint
from sqlalchemy.orm import relationship
from config.database import Base


class GradeDefinition(Base):
    """
    Grade definition within a grading policy.
    Official grades: A+, A, A-, B+, B, B-, C+, C, C-, F
    NO D grade.
    """
    __tablename__ = "grade_definitions"

    grade_id = Column(BigInteger, primary_key=True, autoincrement=True)
    policy_id = Column(BigInteger, ForeignKey("grading_policies.policy_id"), nullable=False)
    grade_symbol = Column(String(5), nullable=False)  # A+, A, A-, B+, B, B-, C+, C, C-, F
    min_percentage = Column(Integer, nullable=False)
    max_percentage = Column(Integer, nullable=False)
    grade_points = Column(Float, nullable=False)
    pass_fail = Column(String(10), default="Pass", nullable=False)  # Pass, Fail
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    policy = relationship("GradingPolicy", back_populates="grade_definitions")

    __table_args__ = (
        UniqueConstraint("policy_id", "grade_symbol", name="uq_policy_grade"),
        CheckConstraint("min_percentage >= 0", name="ck_grade_min_percentage"),
        CheckConstraint("max_percentage <= 100", name="ck_grade_max_percentage"),
        CheckConstraint("min_percentage < max_percentage", name="ck_grade_percentage_range"),
        Index("ix_grade_definitions_policy", "policy_id"),
    )

    def __repr__(self) -> str:
        return f"<GradeDefinition(grade_id={self.grade_id}, symbol='{self.grade_symbol}', points={self.grade_points})>"

    def is_passing(self) -> bool:
        """Check if this grade is a passing grade."""
        return self.pass_fail == "Pass"

    def is_failing(self) -> bool:
        """Check if this grade is a failing grade."""
        return self.pass_fail == "Fail"
