"""
Course Prerequisite model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from config.database import Base


class CoursePrerequisite(Base):
    """
    Course prerequisite relationship.
    """
    __tablename__ = "course_prerequisites"

    prerequisite_id = Column(BigInteger, primary_key=True, autoincrement=True)
    course_id = Column(BigInteger, ForeignKey("courses.course_id"), nullable=False)
    prerequisite_course_id = Column(BigInteger, ForeignKey("courses.course_id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    course = relationship("Course", back_populates="prerequisites", foreign_keys=[course_id])
    prerequisite_course = relationship("Course", back_populates="prerequisite_for", foreign_keys=[prerequisite_course_id])

    __table_args__ = (
        UniqueConstraint("course_id", "prerequisite_course_id", name="uq_course_prerequisite"),
    )

    def __repr__(self) -> str:
        return f"<CoursePrerequisite(course_id={self.course_id}, prerequisite_course_id={self.prerequisite_course_id})>"
