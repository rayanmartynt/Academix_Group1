"""
Assessment repository for assessment-related database operations.
"""
from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session
from database.models.assessment import Assessment
from repositories.base_repository import BaseRepository


class AssessmentRepository(BaseRepository[Assessment]):
    """
    Repository for Assessment model operations.
    """

    def __init__(self, session: Session):
        super().__init__(Assessment, session)

    def get_by_course(self, course_id: int, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all assessments for a course."""
        return self.session.query(Assessment).filter(Assessment.course_id == course_id).offset(skip).limit(limit).all()

    def get_by_course_session(self, course_id: int, session_id: int, semester_id: int, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all assessments for a course in a specific session and semester."""
        return self.session.query(Assessment).filter(
            Assessment.course_id == course_id,
            Assessment.session_id == session_id,
            Assessment.semester_id == semester_id
        ).offset(skip).limit(limit).all()

    def get_by_type(self, assessment_type: str, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all assessments of a specific type."""
        return self.session.query(Assessment).filter(Assessment.type == assessment_type).offset(skip).limit(limit).all()

    def get_active_assessments(self, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all active assessments."""
        return self.session.query(Assessment).filter(Assessment.status == "Active").offset(skip).limit(limit).all()

    def get_total_weight(self, course_id: int, session_id: int, semester_id: int) -> float:
        """Get the total weight of assessments for a course."""
        result = self.session.query(func.sum(Assessment.weight)).filter(
            Assessment.course_id == course_id,
            Assessment.session_id == session_id,
            Assessment.semester_id == semester_id,
            Assessment.status == "Active"
        ).scalar()
        return result or 0.0
