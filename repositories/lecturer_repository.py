"""
Lecturer repository for lecturer-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from database.models.lecturer import Lecturer
from repositories.base_repository import BaseRepository


class LecturerRepository(BaseRepository[Lecturer]):
    """
    Repository for Lecturer model operations.
    """

    def __init__(self, session: Session):
        super().__init__(Lecturer, session)

    def get_by_staff_number(self, staff_number: str) -> Optional[Lecturer]:
        """Get a lecturer by staff number."""
        return self.session.query(Lecturer).filter(Lecturer.staff_number == staff_number).first()

    def get_by_user_id(self, user_id: int) -> Optional[Lecturer]:
        """Get a lecturer by user ID."""
        return self.session.query(Lecturer).filter(Lecturer.user_id == user_id).first()

    def get_by_department(self, department_id: int, skip: int = 0, limit: int = 100) -> List[Lecturer]:
        """Get all lecturers in a department."""
        return self.session.query(Lecturer).filter(Lecturer.department_id == department_id).offset(skip).limit(limit).all()

    def search_by_name(self, name: str, skip: int = 0, limit: int = 100) -> List[Lecturer]:
        """Search lecturers by name (first or last)."""
        return self.session.query(Lecturer).filter(
            (Lecturer.first_name.ilike(f"%{name}%")) |
            (Lecturer.last_name.ilike(f"%{name}%"))
        ).offset(skip).limit(limit).all()

    def staff_number_exists(self, staff_number: str, exclude_id: Optional[int] = None) -> bool:
        """Check if staff number exists (optionally excluding a specific lecturer)."""
        query = self.session.query(Lecturer).filter(Lecturer.staff_number == staff_number)
        if exclude_id:
            query = query.filter(Lecturer.lecturer_id != exclude_id)
        return query.first() is not None
