"""
Assessment Score model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, Integer, String, DateTime, ForeignKey, Index, CheckConstraint
from sqlalchemy.orm import relationship
from config.database import Base


class AssessmentScore(Base):
    """
    Student assessment score model.
    Supports numerical scores and special statuses (GNS, DNA, DNS).
    """
    __tablename__ = "assessment_scores"

    score_id = Column(BigInteger, primary_key=True, autoincrement=True)
    assessment_id = Column(BigInteger, ForeignKey("assessments.assessment_id"), nullable=False)
    registration_id = Column(BigInteger, ForeignKey("course_registrations.registration_id"), nullable=False)
    score = Column(Integer, nullable=True)  # NULL if special_status is set
    special_status = Column(String(10), nullable=True)  # GNS, DNA, DNS, or NULL
    entered_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=True)
    entered_at = Column(DateTime, nullable=True)
    updated_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=True)
    updated_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    assessment = relationship("Assessment", back_populates="assessment_scores")
    registration = relationship("CourseRegistration", back_populates="assessment_scores")

    __table_args__ = (
        CheckConstraint("(score IS NULL AND special_status IS NOT NULL) OR (score IS NOT NULL AND special_status IS NULL)",
                       name="ck_assessment_score_xor_status"),
        CheckConstraint("score >= 0", name="ck_assessment_score_non_negative"),
        Index("ix_assessment_scores_assessment", "assessment_id"),
        Index("ix_assessment_scores_registration", "registration_id"),
    )

    def __repr__(self) -> str:
        if self.special_status:
            return f"<AssessmentScore(score_id={self.score_id}, special_status='{self.special_status}')>"
        return f"<AssessmentScore(score_id={self.score_id}, score={self.score})>"

    def has_score(self) -> bool:
        """Check if a numerical score is present."""
        return self.score is not None

    def has_special_status(self) -> bool:
        """Check if a special status is present."""
        return self.special_status is not None

    def is_gns(self) -> bool:
        """Check if status is GNS (Grade Not Submitted)."""
        return self.special_status == "GNS"

    def is_dna(self) -> bool:
        """Check if status is DNA (Did Not Attend)."""
        return self.special_status == "DNA"

    def is_dns(self) -> bool:
        """Check if status is DNS (Did Not Submit)."""
        return self.special_status == "DNS"
