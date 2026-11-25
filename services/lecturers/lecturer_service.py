"""
Lecturer management service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from database.models.lecturer import Lecturer
from database.models.user import User
from repositories.lecturer_repository import LecturerRepository
from repositories.user_repository import UserRepository
from services.authentication.password_service import PasswordService
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class LecturerService:
    """
    Service for lecturer management operations.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.lecturer_repo = LecturerRepository(session)
        self.user_repo = UserRepository(session)
        self.password_service = PasswordService()
    
    def create_lecturer(self, data: Dict[str, Any], password: str = None, user_id: int = None) -> Lecturer:
        """
        Create a new lecturer with user account.
        If user_id is provided, use existing user account.
        """
        # Validate required fields
        required_fields = ["staff_number", "first_name", "last_name", "email", "username"]
        for field in required_fields:
            if not data.get(field):
                raise ValidationError(f"{field.replace('_', ' ').title()} is required")
        
        # Check for duplicate staff number
        if self.lecturer_repo.staff_number_exists(data["staff_number"]):
            raise DuplicateError(f"Staff number '{data['staff_number']}' already exists")
        
        # Check for existing lecturer with this user
        if user_id:
            existing = self.lecturer_repo.get_by_user_id(user_id)
            if existing:
                raise DuplicateError("This user already has a lecturer profile")
        
        # Get or create user account
        if user_id:
            user = self.user_repo.get_by_id(user_id)
            if not user:
                raise NotFoundError(f"User with ID {user_id} not found")
            if user.role != "Lecturer":
                raise ValidationError("User must have Lecturer role")
        else:
            # Check for duplicate username
            if self.user_repo.username_exists(data["username"]):
                raise DuplicateError(f"Username '{data['username']}' already exists")
            
            # Check for duplicate email
            if self.user_repo.email_exists(data["email"]):
                raise DuplicateError(f"Email '{data['email']}' already exists")
            
            # Create user account
            user = User(
                username=data["username"],
                email=data["email"],
                password_hash=self.password_service.hash_password(password),
                role="Lecturer",
                is_active=True
            )
            user = self.user_repo.create(user)
        
        # Create lecturer profile
        lecturer_data = {
            "user_id": user.user_id,
            "staff_number": data["staff_number"],
            "first_name": data["first_name"],
            "last_name": data["last_name"],
            "other_names": data.get("other_names"),
            "department_id": data.get("department_id"),
            "title": data.get("title"),
            "qualification": data.get("qualification"),
            "phone": data.get("phone")
        }
        
        lecturer = Lecturer(**lecturer_data)
        return self.lecturer_repo.create(lecturer)
    
    def update_lecturer(self, lecturer_id: int, data: Dict[str, Any]) -> Lecturer:
        """
        Update a lecturer profile.
        """
        lecturer = self.lecturer_repo.get_by_id(lecturer_id)
        if not lecturer:
            raise NotFoundError(f"Lecturer with ID {lecturer_id} not found")
        
        # Check for duplicate staff number
        if "staff_number" in data and data["staff_number"] != lecturer.staff_number:
            if self.lecturer_repo.staff_number_exists(data["staff_number"], exclude_id=lecturer_id):
                raise DuplicateError(f"Staff number '{data['staff_number']}' already exists")
        
        # Update lecturer fields
        for key, value in data.items():
            if hasattr(lecturer, key) and key != "user_id":
                setattr(lecturer, key, value)
        
        # Update user email if provided
        if "email" in data and data["email"] != lecturer.user.email:
            if self.user_repo.email_exists(data["email"], exclude_id=lecturer.user_id):
                raise DuplicateError(f"Email '{data['email']}' already exists")
            lecturer.user.email = data["email"]
        
        # Update user username if provided
        if "username" in data and data["username"] != lecturer.user.username:
            if self.user_repo.username_exists(data["username"], exclude_id=lecturer.user_id):
                raise DuplicateError(f"Username '{data['username']}' already exists")
            lecturer.user.username = data["username"]
        
        return self.lecturer_repo.update(lecturer)
    
    def delete_lecturer(self, lecturer_id: int) -> bool:
        """
        Delete a lecturer (deactivate account).
        """
        lecturer = self.lecturer_repo.get_by_id(lecturer_id)
        if not lecturer:
            raise NotFoundError(f"Lecturer with ID {lecturer_id} not found")
        
        # Deactivate user account
        lecturer.user.is_active = False
        return self.lecturer_repo.update(lecturer) is not None
    
    def get_lecturer(self, lecturer_id: int) -> Optional[Lecturer]:
        """Get a lecturer by ID."""
        return self.lecturer_repo.get_by_id(lecturer_id)
    
    def get_lecturer_by_staff_number(self, staff_number: str) -> Optional[Lecturer]:
        """Get a lecturer by staff number."""
        return self.lecturer_repo.get_by_staff_number(staff_number)
    
    def get_lecturer_by_user_id(self, user_id: int) -> Optional[Lecturer]:
        """Get a lecturer by user ID."""
        return self.lecturer_repo.get_by_user_id(user_id)
    
    def search_lecturers(self, query: str, skip: int = 0, limit: int = 100) -> List[Lecturer]:
        """
        Search lecturers by name, staff number, or email.
        """
        # Search by staff number
        lecturer = self.lecturer_repo.get_by_staff_number(query)
        if lecturer:
            return [lecturer]
        
        # Search by name
        lecturers = self.lecturer_repo.search_by_name(query, skip, limit)
        if lecturers:
            return lecturers
        
        # Search by email (through user)
        lecturers = self.session.query(Lecturer).join(Lecturer.user).filter(
            or_(
                Lecturer.user.email.ilike(f"%{query}%"),
                Lecturer.user.username.ilike(f"%{query}%")
            )
        ).offset(skip).limit(limit).all()
        
        return lecturers
    
    def get_lecturers_by_department(self, department_id: int, skip: int = 0, limit: int = 100) -> List[Lecturer]:
        """Get all lecturers in a department."""
        return self.lecturer_repo.get_by_department(department_id, skip, limit)
    
    def get_all_lecturers(self, skip: int = 0, limit: int = 100) -> List[Lecturer]:
        """Get all lecturers with pagination."""
        return self.lecturer_repo.get_all(skip, limit)
    
    def get_lecturer_count(self) -> int:
        """Get total number of lecturers."""
        return self.lecturer_repo.count()
    
    def get_assigned_courses(self, lecturer_id: int, session_id: Optional[int] = None, semester_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get courses assigned to a lecturer.
        """
        from database.models.course import Course
        from database.models.lecturer_assignment import LecturerCourseAssignment
        from database.models.academic_session import AcademicSession
        from database.models.semester import Semester
        
        query = self.session.query(
            Course,
            LecturerCourseAssignment,
            AcademicSession,
            Semester
        ).join(
            LecturerCourseAssignment,
            LecturerCourseAssignment.course_id == Course.course_id
        ).join(
            AcademicSession,
            LecturerCourseAssignment.session_id == AcademicSession.session_id
        ).join(
            Semester,
            LecturerCourseAssignment.semester_id == Semester.semester_id
        ).filter(
            LecturerCourseAssignment.lecturer_id == lecturer_id
        )
        
        if session_id:
            query = query.filter(LecturerCourseAssignment.session_id == session_id)
        if semester_id:
            query = query.filter(LecturerCourseAssignment.semester_id == semester_id)
        
        results = query.all()
        
        return [
            {
                "course": course,
                "assignment": assignment,
                "session": session,
                "semester": semester
            }
            for course, assignment, session, semester in results
        ]
    
    def assign_course(self, lecturer_id: int, course_id: int, session_id: int, semester_id: int, assigned_by: int) -> Dict[str, Any]:
        """
        Assign a course to a lecturer.
        """
        from database.models.lecturer_assignment import LecturerCourseAssignment
        from database.models.course import Course
        from database.models.academic_session import AcademicSession
        from database.models.semester import Semester
        
        # Validate lecturer exists
        lecturer = self.get_lecturer(lecturer_id)
        if not lecturer:
            raise NotFoundError(f"Lecturer with ID {lecturer_id} not found")
        
        # Validate course exists
        course = self.session.query(Course).filter(Course.course_id == course_id).first()
        if not course:
            raise NotFoundError(f"Course with ID {course_id} not found")
        
        # Validate session exists
        session = self.session.query(AcademicSession).filter(AcademicSession.session_id == session_id).first()
        if not session:
            raise NotFoundError(f"Academic session with ID {session_id} not found")
        
        # Validate semester exists
        semester = self.session.query(Semester).filter(Semester.semester_id == semester_id).first()
        if not semester:
            raise NotFoundError(f"Semester with ID {semester_id} not found")
        
        # One course per lecturer
        existing_any = self.session.query(LecturerCourseAssignment).filter(
            LecturerCourseAssignment.lecturer_id == lecturer_id
        ).first()
        if existing_any:
            raise ValidationError(
                "This lecturer already has a course assigned. "
                "Remove the existing assignment first.")

        # Check for duplicate assignment
        existing = self.session.query(LecturerCourseAssignment).filter(
            LecturerCourseAssignment.lecturer_id == lecturer_id,
            LecturerCourseAssignment.course_id == course_id,
            LecturerCourseAssignment.session_id == session_id,
            LecturerCourseAssignment.semester_id == semester_id
        ).first()
        
        if existing:
            raise DuplicateError("This course is already assigned to this lecturer for this session/semester")
        
        # Create assignment
        assignment = LecturerCourseAssignment(
            lecturer_id=lecturer_id,
            course_id=course_id,
            session_id=session_id,
            semester_id=semester_id,
            assigned_by=assigned_by
        )
        
        self.session.add(assignment)
        self.session.commit()
        
        return {
            "lecturer": lecturer,
            "course": course,
            "session": session,
            "semester": semester,
            "assignment": assignment
        }
    
    def remove_course_assignment(self, assignment_id: int) -> bool:
        """
        Remove a course assignment.
        """
        from database.models.lecturer_assignment import LecturerCourseAssignment
        
        assignment = self.session.query(LecturerCourseAssignment).filter(
            LecturerCourseAssignment.assignment_id == assignment_id
        ).first()
        
        if not assignment:
            raise NotFoundError(f"Assignment with ID {assignment_id} not found")
        
        self.session.delete(assignment)
        self.session.commit()
        return True
