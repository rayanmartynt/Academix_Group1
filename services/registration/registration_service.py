"""
Course registration service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from database.models.course_registration import CourseRegistration
from database.models.student import Student
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from repositories.base_repository import BaseRepository
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class CourseRegistrationRepository(BaseRepository[CourseRegistration]):
    """Repository for CourseRegistration operations."""
    
    def __init__(self, session: Session):
        super().__init__(CourseRegistration, session)
    
    def get_by_student(self, student_id: int, skip: int = 0, limit: int = 100) -> List[CourseRegistration]:
        """Get all registrations for a student."""
        return self.session.query(CourseRegistration).filter(
            CourseRegistration.student_id == student_id
        ).offset(skip).limit(limit).all()
    
    def get_by_course(self, course_id: int, skip: int = 0, limit: int = 100) -> List[CourseRegistration]:
        """Get all registrations for a course."""
        return self.session.query(CourseRegistration).filter(
            CourseRegistration.course_id == course_id
        ).offset(skip).limit(limit).all()
    
    def get_by_session_semester(self, session_id: int, semester_id: int, skip: int = 0, limit: int = 100) -> List[CourseRegistration]:
        """Get all registrations for a session/semester."""
        return self.session.query(CourseRegistration).filter(
            CourseRegistration.session_id == session_id,
            CourseRegistration.semester_id == semester_id
        ).offset(skip).limit(limit).all()
    
    def get_by_student_session(self, student_id: int, session_id: int, semester_id: Optional[int] = None) -> List[CourseRegistration]:
        """Get registrations for a student in a session/semester."""
        query = self.session.query(CourseRegistration).filter(
            CourseRegistration.student_id == student_id,
            CourseRegistration.session_id == session_id
        )
        if semester_id:
            query = query.filter(CourseRegistration.semester_id == semester_id)
        return query.all()
    
    def registration_exists(self, student_id: int, course_id: int, session_id: int, semester_id: int) -> bool:
        """Check if a registration already exists."""
        return self.session.query(CourseRegistration).filter(
            CourseRegistration.student_id == student_id,
            CourseRegistration.course_id == course_id,
            CourseRegistration.session_id == session_id,
            CourseRegistration.semester_id == semester_id
        ).first() is not None
    
    def get_enrollment_count(self, course_id: int, session_id: int, semester_id: int) -> int:
        """Get the number of students registered for a course."""
        return self.session.query(func.count(CourseRegistration.registration_id)).filter(
            CourseRegistration.course_id == course_id,
            CourseRegistration.session_id == session_id,
            CourseRegistration.semester_id == semester_id,
            CourseRegistration.status == "Registered"
        ).scalar()


class CourseRegistrationService:
    """
    Service for course registration operations.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.registration_repo = CourseRegistrationRepository(session)
    
    def register_student(self, student_id: int, course_id: int, session_id: int, semester_id: int) -> CourseRegistration:
        """
        Register a student for a course.
        """
        # Validate student exists
        student = self.session.query(Student).filter(Student.student_id == student_id).first()
        if not student:
            raise NotFoundError(f"Student with ID {student_id} not found")
        
        if not student.is_active():
            raise ValidationError("Cannot register inactive student")
        
        # Validate course exists
        course = self.session.query(Course).filter(Course.course_id == course_id).first()
        if not course:
            raise NotFoundError(f"Course with ID {course_id} not found")
        
        if course.status != "Active":
            raise ValidationError("Cannot register for inactive course")
        
        # Validate session exists
        session = self.session.query(AcademicSession).filter(AcademicSession.session_id == session_id).first()
        if not session:
            raise NotFoundError(f"Academic session with ID {session_id} not found")
        
        # Validate semester exists
        semester = self.session.query(Semester).filter(Semester.semester_id == semester_id).first()
        if not semester:
            raise NotFoundError(f"Semester with ID {semester_id} not found")
        
        # Check for duplicate registration
        if self.registration_repo.registration_exists(student_id, course_id, session_id, semester_id):
            raise DuplicateError("Student is already registered for this course in this session/semester")
        
        # Check credit limit (simplified - 24 credit units per semester)
        current_credits = self.get_student_credit_load(student_id, session_id, semester_id)
        if current_credits + course.credit_units > 24:
            raise ValidationError(f"Credit limit exceeded. Current: {current_credits}, Course: {course.credit_units}, Max: 24")
        
        # Create registration
        registration = CourseRegistration(
            student_id=student_id,
            course_id=course_id,
            session_id=session_id,
            semester_id=semester_id,
            status="Registered"
        )
        
        return self.registration_repo.create(registration)
    
    def bulk_register(self, registrations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Register multiple students for courses.
        """
        results = {
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        for idx, reg_data in enumerate(registrations, start=1):
            try:
                self.register_student(
                    student_id=reg_data["student_id"],
                    course_id=reg_data["course_id"],
                    session_id=reg_data["session_id"],
                    semester_id=reg_data["semester_id"]
                )
                results["success"] += 1
            except Exception as e:
                results["errors"].append(f"Registration {idx}: {str(e)}")
                results["failed"] += 1
        
        return results
    
    def unregister_student(self, registration_id: int) -> bool:
        """
        Unregister a student from a course (soft delete).
        """
        registration = self.registration_repo.get_by_id(registration_id)
        if not registration:
            raise NotFoundError(f"Registration with ID {registration_id} not found")
        
        # Check if results already exist
        if registration.course_result:
            raise ValidationError("Cannot unregister - results already exist for this course")
        
        # Soft delete - set status to Dropped
        registration.status = "Dropped"
        return self.registration_repo.update(registration) is not None
    
    def update_registration(self, registration_id: int, data: Dict[str, Any]) -> CourseRegistration:
        """
        Update a registration.
        """
        registration = self.registration_repo.get_by_id(registration_id)
        if not registration:
            raise NotFoundError(f"Registration with ID {registration_id} not found")
        
        # Update fields
        for key, value in data.items():
            if hasattr(registration, key):
                setattr(registration, key, value)
        
        return self.registration_repo.update(registration)
    
    def get_registration(self, registration_id: int) -> Optional[CourseRegistration]:
        """Get a registration by ID."""
        return self.registration_repo.get_by_id(registration_id)
    
    def get_student_registrations(self, student_id: int, session_id: Optional[int] = None, semester_id: Optional[int] = None) -> List[CourseRegistration]:
        """Get all registrations for a student."""
        if session_id and semester_id:
            return self.registration_repo.get_by_student_session(student_id, session_id, semester_id)
        elif session_id:
            return self.registration_repo.get_by_student_session(student_id, session_id)
        else:
            return self.registration_repo.get_by_student(student_id)
    
    def get_course_registrations(self, course_id: int, session_id: Optional[int] = None, semester_id: Optional[int] = None) -> List[CourseRegistration]:
        """Get all registrations for a course."""
        if session_id and semester_id:
            return [r for r in self.registration_repo.get_by_course(course_id) if r.session_id == session_id and r.semester_id == semester_id]
        else:
            return self.registration_repo.get_by_course(course_id)
    
    def get_session_registrations(self, session_id: int, semester_id: int) -> List[CourseRegistration]:
        """Get all registrations for a session/semester."""
        return self.registration_repo.get_by_session_semester(session_id, semester_id)
    
    def get_enrollment_count(self, course_id: int, session_id: int, semester_id: int) -> int:
        """Get the number of students registered for a course."""
        return self.registration_repo.get_enrollment_count(course_id, session_id, semester_id)
    
    def get_student_credit_load(self, student_id: int, session_id: int, semester_id: int) -> int:
        """
        Get the total credit load for a student in a session/semester.
        """
        registrations = self.registration_repo.get_by_student_session(student_id, session_id, semester_id)
        total_credits = 0
        
        for reg in registrations:
            if reg.status == "Registered":
                course = self.session.query(Course).filter(Course.course_id == reg.course_id).first()
                if course:
                    total_credits += course.credit_units
        
        return total_credits
    
    def get_course_roster(self, course_id: int, session_id: int, semester_id: int) -> List[Dict[str, Any]]:
        """
        Get the student roster for a course.
        """
        registrations = self.registration_repo.get_by_session_semester(session_id, semester_id)
        course_regs = [r for r in registrations if r.course_id == course_id and r.status == "Registered"]
        
        roster = []
        for reg in course_regs:
            student = self.session.query(Student).filter(Student.student_id == reg.student_id).first()
            if student:
                roster.append({
                    "registration": reg,
                    "student": student,
                    "student_number": student.student_number,
                    "student_name": student.full_name,
                    "status": reg.status
                })
        
        return roster
    
    def validate_registration(self, registration_id: int) -> Dict[str, Any]:
        """
        Validate a registration and return status.
        """
        registration = self.registration_repo.get_by_id(registration_id)
        if not registration:
            raise NotFoundError(f"Registration with ID {registration_id} not found")
        
        issues = []
        
        # Check student status
        student = self.session.query(Student).filter(Student.student_id == registration.student_id).first()
        if not student:
            issues.append("Student not found")
        elif not student.is_active():
            issues.append("Student is not active")
        
        # Check course status
        course = self.session.query(Course).filter(Course.course_id == registration.course_id).first()
        if not course:
            issues.append("Course not found")
        elif course.status != "Active":
            issues.append("Course is not active")
        
        # Check for duplicate
        if self.registration_repo.registration_exists(
            registration.student_id,
            registration.course_id,
            registration.session_id,
            registration.semester_id
        ) and registration.status == "Registered":
            # This is the current registration, so it's fine
            pass
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "registration": registration
        }
    
    def get_registration_history(self, student_id: int) -> List[CourseRegistration]:
        """
        Get registration history for a student.
        """
        return self.registration_repo.get_by_student(student_id)
    
    def import_registrations_from_csv(self, csv_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Import registrations from CSV data.
        """
        results = {
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        for row_idx, row in enumerate(csv_data, start=1):
            try:
                # Validate required fields
                required = ["student_id", "course_id", "session_id", "semester_id"]
                missing = [field for field in required if not row.get(field)]
                if missing:
                    results["errors"].append(f"Row {row_idx}: Missing fields: {', '.join(missing)}")
                    results["failed"] += 1
                    continue
                
                # Create registration
                self.register_student(
                    student_id=int(row["student_id"]),
                    course_id=int(row["course_id"]),
                    session_id=int(row["session_id"]),
                    semester_id=int(row["semester_id"])
                )
                results["success"] += 1
                
            except Exception as e:
                results["errors"].append(f"Row {row_idx}: {str(e)}")
                results["failed"] += 1
        
        return results
    
    def export_registrations_to_csv(self, registrations: List[CourseRegistration]) -> List[Dict[str, Any]]:
        """
        Export registrations to CSV format.
        """
        csv_data = []
        for reg in registrations:
            student = self.session.query(Student).filter(Student.student_id == reg.student_id).first()
            course = self.session.query(Course).filter(Course.course_id == reg.course_id).first()
            session = self.session.query(AcademicSession).filter(AcademicSession.session_id == reg.session_id).first()
            semester = self.session.query(Semester).filter(Semester.semester_id == reg.semester_id).first()
            
            csv_data.append({
                "registration_id": reg.registration_id,
                "student_number": student.student_number if student else "",
                "student_name": student.full_name if student else "",
                "course_code": course.course_code if course else "",
                "course_title": course.title if course else "",
                "session": session.name if session else "",
                "semester": semester.name if semester else "",
                "status": reg.status,
                "registration_date": reg.registration_date.strftime("%Y-%m-%d") if reg.registration_date else ""
            })
        
        return csv_data
