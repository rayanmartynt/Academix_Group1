"""
Course management service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from database.models.course import Course
from database.models.course_prerequisite import CoursePrerequisite
from database.models.faculty import Faculty
from database.models.department import Department
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
from repositories.course_repository import CourseRepository
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class CourseService:
    """
    Service for course management operations.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.course_repo = CourseRepository(session)
    
    def create_course(self, data: Dict[str, Any]) -> Course:
        """
        Create a new course.
        """
        # Validate required fields
        required_fields = ["course_code", "title", "credit_units", "faculty_id", "department_id"]
        for field in required_fields:
            if not data.get(field):
                raise ValidationError(f"{field.replace('_', ' ').title()} is required")
        
        # Validate credit units
        if data["credit_units"] <= 0:
            raise ValidationError("Credit units must be positive")
        
        # Check for duplicate course code
        if self.course_repo.course_code_exists(data["course_code"]):
            raise DuplicateError(f"Course code '{data['course_code']}' already exists")
        
        # Validate relationships exist
        faculty = self.session.query(Faculty).filter(Faculty.faculty_id == data["faculty_id"]).first()
        if not faculty:
            raise NotFoundError(f"Faculty with ID {data['faculty_id']} not found")
        
        department = self.session.query(Department).filter(Department.department_id == data["department_id"]).first()
        if not department:
            raise NotFoundError(f"Department with ID {data['department_id']} not found")
        
        if data.get("programme_id"):
            programme = self.session.query(Programme).filter(Programme.programme_id == data["programme_id"]).first()
            if not programme:
                raise NotFoundError(f"Programme with ID {data['programme_id']} not found")
        
        if data.get("level_id"):
            level = self.session.query(AcademicLevel).filter(AcademicLevel.level_id == data["level_id"]).first()
            if not level:
                raise NotFoundError(f"Academic level with ID {data['level_id']} not found")
        
        course = Course(**data)
        return self.course_repo.create(course)
    
    def update_course(self, course_id: int, data: Dict[str, Any]) -> Course:
        """
        Update a course.
        """
        course = self.course_repo.get_by_id(course_id)
        if not course:
            raise NotFoundError(f"Course with ID {course_id} not found")
        
        # Check for duplicate course code
        if "course_code" in data and data["course_code"] != course.course_code:
            if self.course_repo.course_code_exists(data["course_code"], exclude_id=course_id):
                raise DuplicateError(f"Course code '{data['course_code']}' already exists")
        
        # Validate credit units
        if "credit_units" in data and data["credit_units"] <= 0:
            raise ValidationError("Credit units must be positive")
        
        # Validate relationships if provided
        if "faculty_id" in data:
            faculty = self.session.query(Faculty).filter(Faculty.faculty_id == data["faculty_id"]).first()
            if not faculty:
                raise NotFoundError(f"Faculty with ID {data['faculty_id']} not found")
        
        if "department_id" in data:
            department = self.session.query(Department).filter(Department.department_id == data["department_id"]).first()
            if not department:
                raise NotFoundError(f"Department with ID {data['department_id']} not found")
        
        if "programme_id" in data and data["programme_id"]:
            programme = self.session.query(Programme).filter(Programme.programme_id == data["programme_id"]).first()
            if not programme:
                raise NotFoundError(f"Programme with ID {data['programme_id']} not found")
        
        if "level_id" in data and data["level_id"]:
            level = self.session.query(AcademicLevel).filter(AcademicLevel.level_id == data["level_id"]).first()
            if not level:
                raise NotFoundError(f"Academic level with ID {data['level_id']} not found")
        
        # Update fields
        for key, value in data.items():
            if hasattr(course, key):
                setattr(course, key, value)
        
        return self.course_repo.update(course)
    
    def delete_course(self, course_id: int) -> bool:
        """
        Delete a course (soft delete - set status to Inactive).
        """
        course = self.course_repo.get_by_id(course_id)
        if not course:
            raise NotFoundError(f"Course with ID {course_id} not found")
        
        # Check if course has registrations or results
        if course.course_registrations:
            raise ValidationError("Cannot delete course with existing registrations")
        
        # Soft delete - set status to Inactive
        course.status = "Inactive"
        return self.course_repo.update(course) is not None
    
    def get_course(self, course_id: int) -> Optional[Course]:
        """Get a course by ID."""
        return self.course_repo.get_by_id(course_id)
    
    def get_course_by_code(self, course_code: str) -> Optional[Course]:
        """Get a course by course code."""
        return self.course_repo.get_by_code(course_code)
    
    def search_courses(self, query: str, skip: int = 0, limit: int = 100) -> List[Course]:
        """
        Search courses by code or title.
        """
        # Search by course code
        course = self.course_repo.get_by_code(query)
        if course:
            return [course]
        
        # Search by title
        return self.course_repo.search_by_title(query, skip, limit)
    
    def filter_courses(self, **filters) -> List[Course]:
        """
        Filter courses by various criteria.
        """
        query = self.session.query(Course)
        
        # Apply filters
        if filters.get("faculty_id"):
            query = query.filter(Course.faculty_id == filters["faculty_id"])
        if filters.get("department_id"):
            query = query.filter(Course.department_id == filters["department_id"])
        if filters.get("programme_id"):
            query = query.filter(Course.programme_id == filters["programme_id"])
        if filters.get("level_id"):
            query = query.filter(Course.level_id == filters["level_id"])
        if filters.get("status"):
            query = query.filter(Course.status == filters["status"])
        
        # Pagination
        skip = filters.get("skip", 0)
        limit = filters.get("limit", 100)
        
        return query.offset(skip).limit(limit).all()
    
    def get_all_courses(self, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses with pagination."""
        return self.course_repo.get_all(skip, limit)
    
    def get_active_courses(self, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all active courses."""
        return self.course_repo.get_active_courses(skip, limit)
    
    def get_courses_by_faculty(self, faculty_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses in a faculty."""
        return self.course_repo.get_by_faculty(faculty_id, skip, limit)
    
    def get_courses_by_department(self, department_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses in a department."""
        return self.course_repo.get_by_department(department_id, skip, limit)
    
    def get_courses_by_programme(self, programme_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses in a programme."""
        return self.course_repo.get_by_programme(programme_id, skip, limit)
    
    def get_courses_by_level(self, level_id: int, skip: int = 0, limit: int = 100) -> List[Course]:
        """Get all courses at a specific level."""
        return self.course_repo.get_by_level(level_id, skip, limit)
    
    def get_course_count(self) -> int:
        """Get total number of courses."""
        return self.course_repo.count()
    
    def get_active_course_count(self) -> int:
        """Get number of active courses."""
        return self.session.query(func.count(Course.course_id)).filter(Course.status == "Active").scalar()
    
    # Prerequisite operations
    def add_prerequisite(self, course_id: int, prerequisite_course_id: int) -> CoursePrerequisite:
        """
        Add a prerequisite to a course.
        """
        # Validate course exists
        course = self.get_course(course_id)
        if not course:
            raise NotFoundError(f"Course with ID {course_id} not found")
        
        # Validate prerequisite course exists
        prerequisite = self.get_course(prerequisite_course_id)
        if not prerequisite:
            raise NotFoundError(f"Prerequisite course with ID {prerequisite_course_id} not found")
        
        # Check if prerequisite already exists
        existing = self.session.query(CoursePrerequisite).filter(
            CoursePrerequisite.course_id == course_id,
            CoursePrerequisite.prerequisite_course_id == prerequisite_course_id
        ).first()
        
        if existing:
            raise DuplicateError("Prerequisite already exists")
        
        # Check for circular dependency (simplified check)
        if course_id == prerequisite_course_id:
            raise ValidationError("A course cannot be its own prerequisite")
        
        prerequisite_obj = CoursePrerequisite(
            course_id=course_id,
            prerequisite_course_id=prerequisite_course_id
        )
        
        self.session.add(prerequisite_obj)
        self.session.commit()
        
        return prerequisite_obj
    
    def remove_prerequisite(self, prerequisite_id: int) -> bool:
        """
        Remove a prerequisite.
        """
        prerequisite = self.session.query(CoursePrerequisite).filter(
            CoursePrerequisite.prerequisite_id == prerequisite_id
        ).first()
        
        if not prerequisite:
            raise NotFoundError(f"Prerequisite with ID {prerequisite_id} not found")
        
        self.session.delete(prerequisite)
        self.session.commit()
        return True
    
    def get_prerequisites(self, course_id: int) -> List[Course]:
        """
        Get all prerequisites for a course.
        """
        prerequisites = self.session.query(Course).join(
            CoursePrerequisite,
            Course.course_id == CoursePrerequisite.prerequisite_course_id
        ).filter(
            CoursePrerequisite.course_id == course_id
        ).all()
        
        return prerequisites
    
    def get_course_performance(self, course_id: int) -> Dict[str, Any]:
        """
        Get course performance statistics.
        """
        from database.models.course_result import CourseResult
        from database.models.course_registration import CourseRegistration
        
        # Get total registrations
        total_registrations = self.session.query(func.count(CourseRegistration.registration_id)).filter(
            CourseRegistration.course_id == course_id
        ).scalar()
        
        # Get published results
        published_results = self.session.query(CourseResult).join(
            CourseRegistration,
            CourseResult.registration_id == CourseRegistration.registration_id
        ).filter(
            CourseRegistration.course_id == course_id,
            CourseResult.status == "Published"
        ).all()
        
        # Calculate statistics
        total_results = len(published_results)
        passed = sum(1 for r in published_results if r.grade_points and r.grade_points > 0)
        failed = sum(1 for r in published_results if r.grade_points and r.grade_points == 0)
        
        # Grade distribution
        grade_distribution = {}
        for result in published_results:
            grade = result.grade_symbol or "N/A"
            grade_distribution[grade] = grade_distribution.get(grade, 0) + 1
        
        # GPA calculation
        total_credits = sum(r.credit_units or 0 for r in published_results)
        total_points = sum((r.credit_units or 0) * (r.grade_points or 0) for r in published_results)
        average_gpa = total_points / total_credits if total_credits > 0 else 0
        
        return {
            "total_registrations": total_registrations,
            "total_results": total_results,
            "passed": passed,
            "failed": failed,
            "pass_rate": (passed / total_results * 100) if total_results > 0 else 0,
            "fail_rate": (failed / total_results * 100) if total_results > 0 else 0,
            "grade_distribution": grade_distribution,
            "average_gpa": average_gpa,
            "total_credit_units": total_credits
        }
