"""
Student management service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from database.models.student import Student
from database.models.user import User
from repositories.student_repository import StudentRepository
from repositories.user_repository import UserRepository
from services.authentication.password_service import PasswordService
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class StudentService:
    """
    Service for student management operations.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.student_repo = StudentRepository(session)
        self.user_repo = UserRepository(session)
        self.password_service = PasswordService()
    
    def create_student(self, data: Dict[str, Any], password: str = None, user_id: int = None) -> Student:
        """
        Create a new student with user account.
        If user_id is provided, use existing user account.
        """
        # Validate required fields
        required_fields = ["student_number", "first_name", "last_name", "email", "username"]
        for field in required_fields:
            if not data.get(field):
                raise ValidationError(f"{field.replace('_', ' ').title()} is required")
        
        # Check for duplicate student number
        if self.student_repo.student_number_exists(data["student_number"]):
            raise DuplicateError(f"Student number '{data['student_number']}' already exists")
        
        # Check for existing student with this user
        if user_id:
            existing = self.student_repo.get_by_user_id(user_id)
            if existing:
                raise DuplicateError("This user already has a student profile")
        
        # Get or create user account
        if user_id:
            user = self.user_repo.get_by_id(user_id)
            if not user:
                raise NotFoundError(f"User with ID {user_id} not found")
            if user.role != "Student":
                raise ValidationError("User must have Student role")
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
                role="Student",
                is_active=True
            )
            user = self.user_repo.create(user)
        
        # Create student profile
        student_data = {
            "user_id": user.user_id,
            "student_number": data["student_number"],
            "first_name": data["first_name"],
            "last_name": data["last_name"],
            "other_names": data.get("other_names"),
            "programme_id": data.get("programme_id"),
            "level_id": data.get("level_id"),
            "admission_year": data.get("admission_year"),
            "current_level": data.get("current_level"),
            "status": data.get("status", "Active"),
            "phone": data.get("phone"),
            "address": data.get("address"),
            "photo_path": data.get("photo_path")
        }
        
        student = Student(**student_data)
        return self.student_repo.create(student)
    
    def update_student(self, student_id: int, data: Dict[str, Any]) -> Student:
        """
        Update a student profile.
        """
        student = self.student_repo.get_by_id(student_id)
        if not student:
            raise NotFoundError(f"Student with ID {student_id} not found")
        
        # Check for duplicate student number
        if "student_number" in data and data["student_number"] != student.student_number:
            if self.student_repo.student_number_exists(data["student_number"], exclude_id=student_id):
                raise DuplicateError(f"Student number '{data['student_number']}' already exists")
        
        # Update student fields
        for key, value in data.items():
            if hasattr(student, key) and key != "user_id":
                setattr(student, key, value)
        
        # Update user email if provided
        if "email" in data and data["email"] != student.user.email:
            if self.user_repo.email_exists(data["email"], exclude_id=student.user_id):
                raise DuplicateError(f"Email '{data['email']}' already exists")
            student.user.email = data["email"]
        
        # Update user username if provided
        if "username" in data and data["username"] != student.user.username:
            if self.user_repo.username_exists(data["username"], exclude_id=student.user_id):
                raise DuplicateError(f"Username '{data['username']}' already exists")
            student.user.username = data["username"]
        
        return self.student_repo.update(student)
    
    def delete_student(self, student_id: int) -> bool:
        """
        Delete a student (soft delete - set status to Withdrawn).
        """
        student = self.student_repo.get_by_id(student_id)
        if not student:
            raise NotFoundError(f"Student with ID {student_id} not found")
        
        # Soft delete - set status to Withdrawn
        student.status = "Withdrawn"
        student.user.is_active = False
        return self.student_repo.update(student) is not None
    
    def get_student(self, student_id: int) -> Optional[Student]:
        """Get a student by ID."""
        return self.student_repo.get_by_id(student_id)
    
    def get_student_by_number(self, student_number: str) -> Optional[Student]:
        """Get a student by student number."""
        return self.student_repo.get_by_student_number(student_number)
    
    def get_student_by_user_id(self, user_id: int) -> Optional[Student]:
        """Get a student by user ID."""
        return self.student_repo.get_by_user_id(user_id)
    
    def search_students(self, query: str, skip: int = 0, limit: int = 100) -> List[Student]:
        """
        Search students by name, student number, or email.
        """
        # Search by student number
        student = self.student_repo.get_by_student_number(query)
        if student:
            return [student]
        
        # Search by name
        students = self.student_repo.search_by_name(query, skip, limit)
        if students:
            return students
        
        # Search by email (through user)
        from sqlalchemy import or_
        students = self.session.query(Student).join(Student.user).filter(
            or_(
                Student.user.email.ilike(f"%{query}%"),
                Student.user.username.ilike(f"%{query}%")
            )
        ).offset(skip).limit(limit).all()
        
        return students
    
    def filter_students(self, **filters) -> List[Student]:
        """
        Filter students by various criteria.
        """
        query = self.session.query(Student)
        
        # Apply filters
        if filters.get("status"):
            query = query.filter(Student.status == filters["status"])
        if filters.get("programme_id"):
            query = query.filter(Student.programme_id == filters["programme_id"])
        if filters.get("level_id"):
            query = query.filter(Student.level_id == filters["level_id"])
        if filters.get("admission_year"):
            query = query.filter(Student.admission_year == filters["admission_year"])
        
        # Pagination
        skip = filters.get("skip", 0)
        limit = filters.get("limit", 100)
        
        return query.offset(skip).limit(limit).all()
    
    def get_all_students(self, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all students with pagination."""
        return self.student_repo.get_all(skip, limit)
    
    def get_active_students(self, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all active students."""
        return self.student_repo.get_active_students(skip, limit)
    
    def get_students_by_programme(self, programme_id: int, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all students in a programme."""
        return self.student_repo.get_by_programme(programme_id, skip, limit)
    
    def get_students_by_level(self, level_id: int, skip: int = 0, limit: int = 100) -> List[Student]:
        """Get all students at a specific level."""
        return self.student_repo.get_by_level(level_id, skip, limit)
    
    def get_student_count(self) -> int:
        """Get total number of students."""
        return self.student_repo.count()
    
    def get_active_student_count(self) -> int:
        """Get number of active students."""
        return self.session.query(func.count(Student.student_id)).filter(Student.status == "Active").scalar()
    
    def import_students_from_csv(self, csv_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Import students from CSV data.
        Returns summary of import results.
        """
        results = {
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        for row_idx, row in enumerate(csv_data, start=1):
            try:
                # Validate required fields
                required = ["student_number", "first_name", "last_name", "email", "username", "password"]
                missing = [field for field in required if not row.get(field)]
                if missing:
                    results["errors"].append(f"Row {row_idx}: Missing fields: {', '.join(missing)}")
                    results["failed"] += 1
                    continue
                
                # Create student
                self.create_student(row, row["password"])
                results["success"] += 1
                
            except Exception as e:
                results["errors"].append(f"Row {row_idx}: {str(e)}")
                results["failed"] += 1
        
        return results
    
    def export_students_to_csv(self, students: List[Student]) -> List[Dict[str, Any]]:
        """
        Export students to CSV format.
        """
        csv_data = []
        for student in students:
            csv_data.append({
                "student_number": student.student_number,
                "first_name": student.first_name,
                "last_name": student.last_name,
                "other_names": student.other_names or "",
                "email": student.user.email,
                "username": student.user.username,
                "phone": student.phone or "",
                "status": student.status,
                "programme_id": student.programme_id or "",
                "level_id": student.level_id or "",
                "admission_year": student.admission_year or "",
                "current_level": student.current_level or ""
            })
        return csv_data
