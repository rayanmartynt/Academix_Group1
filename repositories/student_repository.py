"""
Student repository for student-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from database.models.student import Student
from repositories.base_repository import BaseRepository


class StudentRepository(BaseRepository[Student]):
    """
    Repository for Student model operations.
    """

    def __init__(self, session: Session):
        super().__init__(Student, session)

    def get_by_student_number(self, student_number: str) -> Optional[Student]:
        """Get a student by student number."""
        return self.session.query(Student).filter(Student.student_number == student_number).first()

    def get_by_user_id(self, user_id: int) -> Optional[Student]:
        """Get a student by user ID."""
        return self.session.query(Student).filter(Student.user_id == user_id).first()

    def get_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all students with a specific status."""
        return self.session.query(Student).filter(Student.status == status).offset(skip).limit(limit).all()

    def get_by_programme(self, programme_id: int, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all students in a programme."""
        return self.session.query(Student).filter(Student.programme_id == programme_id).offset(skip).limit(limit).all()

    def get_by_level(self, level_id: int, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all students at a specific academic level."""
        return self.session.query(Student).filter(Student.level_id == level_id).offset(skip).limit(limit).all()

    def search_by_name(self, name: str, skip: int = 0, limit: int = 100) -> List[Student]:
        """Search students by name (first or last)."""
        return self.session.query(Student).filter(
            (Student.first_name.ilike(f"%{name}%")) |
            (Student.last_name.ilike(f"%{name}%"))
        ).offset(skip).limit(limit).all()

    def student_number_exists(self, student_number: str, exclude_id: Optional[int] = None) -> bool:
        """Check if student number exists (optionally excluding a specific student)."""
        query = self.session.query(Student).filter(Student.student_number == student_number)
        if exclude_id:
            query = query.filter(Student.student_id != exclude_id)
        return query.first() is not None

    def get_active_students(self, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all active students."""
        return self.get_by_status("Active", skip, limit)
