"""
Result repository for result-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from database.models.course_result import CourseResult
from repositories.base_repository import BaseRepository


class ResultRepository(BaseRepository[CourseResult]):
    """
    Repository for CourseResult model operations.
    """

    def __init__(self, session: Session):
        super().__init__(CourseResult, session)

    def get_by_registration(self, registration_id: int) -> Optional[CourseResult]:
        """Get a result by registration ID."""
        return self.session.query(CourseResult).filter(CourseResult.registration_id == registration_id).first()

    def get_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List[CourseResult]:
        """Get all results with a specific status."""
        return self.session.query(CourseResult).filter(CourseResult.status == status).offset(skip).limit(limit).all()

    def get_by_session(self, session_id: int, skip: int = 0, limit: int = 100) -> List[CourseResult]:
        """Get all results for a session."""
        return self.session.query(CourseResult).filter(CourseResult.session_id == session_id).offset(skip).limit(limit).all()

    def get_published_results(self, skip: int = 0, limit: int = 100) -> List[CourseResult]:
        """Get all published results."""
        return self.get_by_status("Published", skip, limit)

    def get_pending_review(self, skip: int = 0, limit: int = 100) -> List[CourseResult]:
        """Get all results pending review."""
        return self.session.query(CourseResult).filter(
            CourseResult.status.in_(["Submitted", "Under Review"])
        ).offset(skip).limit(limit).all()

    def get_by_student_session(self, student_id: int, session_id: int, semester_id: Optional[int] = None) -> List[CourseResult]:
        """Get all results for a student in a session/semester."""
        from database.models.course_registration import CourseRegistration
        query = self.session.query(CourseResult).join(CourseRegistration).filter(
            CourseRegistration.student_id == student_id,
            CourseResult.session_id == session_id
        )
        if semester_id:
            query = query.filter(CourseResult.semester_id == semester_id)
        return query.all()
