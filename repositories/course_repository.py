"""
Course repository for course-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from database.models.course import Course
from repositories.base_repository import BaseRepository


class CourseRepository(BaseRepository[Course]):
    """
    Repository for Course model operations.
    """

    def __init__(self, session: Session):
        super().__init__(Course, session)

    def get_by_code(self, course_code: str) -> Optional[Course]:
        """Get a course by course code."""
        return self.session.query(Course).filter(Course.course_code == course_code).first()

    def get_by_faculty(self, faculty_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses in a faculty."""
        return self.session.query(Course).filter(Course.faculty_id == faculty_id).offset(skip).limit(limit).all()

    def get_by_department(self, department_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses in a department."""
        return self.session.query(Course).filter(Course.department_id == department_id).offset(skip).limit(limit).all()

    def get_by_programme(self, programme_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses in a programme."""
        return self.session.query(Course).filter(Course.programme_id == programme_id).offset(skip).limit(limit).all()

    def get_by_level(self, level_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses at a specific level."""
        return self.session.query(Course).filter(Course.level_id == level_id).offset(skip).limit(limit).all()

    def get_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses with a specific status."""
        return self.session.query(Course).filter(Course.status == status).offset(skip).limit(limit).all()

    def get_active_courses(self, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all active courses."""
        return self.get_by_status("Active", skip, limit)

    def search_by_title(self, title: str, skip: int = 0, limit: int = 100) -> List[Course]:
        """Search courses by title."""
        return self.session.query(Course).filter(Course.title.ilike(f"%{title}%")).offset(skip).limit(limit).all()

    def course_code_exists(self, course_code: str, exclude_id: Optional[int] = None) -> bool:
        """Check if course code exists (optionally excluding a specific course)."""
        query = self.session.query(Course).filter(Course.course_code == course_code)
        if exclude_id:
            query = query.filter(Course.course_id != exclude_id)
        return query.first() is not None
