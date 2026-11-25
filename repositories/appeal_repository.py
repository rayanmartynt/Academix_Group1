"""
Appeal repository for appeal-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from database.models.result_appeal import ResultAppeal
from repositories.base_repository import BaseRepository


class AppealRepository(BaseRepository[ResultAppeal]):
    """
    Repository for ResultAppeal model operations.
    """

    def __init__(self, session: Session):
        super().__init__(ResultAppeal, session)

    def get_by_student(self, student_id: int, skip: int = 0, limit: int = 100) -> List[ResultAppeal]:
        """Get all appeals for a student."""
        return self.session.query(ResultAppeal).filter(ResultAppeal.student_id == student_id).offset(skip).limit(limit).all()

    def get_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List[ResultAppeal]:
        """Get all appeals with a specific status."""
        return self.session.query(ResultAppeal).filter(ResultAppeal.status == status).offset(skip).limit(limit).all()

    def get_by_course(self, course_id: int, skip: int = 0, limit: int = 100) -> List[ResultAppeal]:
        """Get all appeals for a course."""
        return self.session.query(ResultAppeal).filter(ResultAppeal.course_id == course_id).offset(skip).limit(limit).all()

    def get_pending_appeals(self, skip: int = 0, limit: int = 100) -> List[ResultAppeal]:
        """Get all pending appeals."""
        return self.session.query(ResultAppeal).filter(
            ResultAppeal.status.in_(["Submitted", "Under Review", "Awaiting Lecturer"])
        ).offset(skip).limit(limit).all()

    def get_by_reviewer(self, reviewer_id: int, skip: int = 0, limit: int = 100) -> List[ResultAppeal]:
        """Get all appeals assigned to a reviewer."""
        return self.session.query(ResultAppeal).filter(ResultAppeal.assigned_reviewer == reviewer_id).offset(skip).limit(limit).all()
