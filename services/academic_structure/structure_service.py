"""
Academic structure services for managing faculties, departments, programmes.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models.faculty import Faculty
from database.models.department import Department
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from repositories.base_repository import BaseRepository
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class FacultyRepository(BaseRepository[Faculty]):
    """Repository for Faculty operations."""
    
    def __init__(self, session: Session):
        super().__init__(Faculty, session)
    
    def get_by_code(self, code: str) -> Optional[Faculty]:
        """Get faculty by code."""
        return self.session.query(Faculty).filter(Faculty.code == code).first()
    
    def get_by_institution(self, institution_id: int) -> List[Faculty]:
        """Get all faculties for an institution."""
        return self.session.query(Faculty).filter(Faculty.institution_id == institution_id).all()
    
    def code_exists(self, code: str, exclude_id: Optional[int] = None) -> bool:
        """Check if faculty code exists."""
        query = self.session.query(Faculty).filter(Faculty.code == code)
        if exclude_id:
            query = query.filter(Faculty.faculty_id != exclude_id)
        return query.first() is not None


class DepartmentRepository(BaseRepository[Department]):
    """Repository for Department operations."""
    
    def __init__(self, session: Session):
        super().__init__(Department, session)
    
    def get_by_faculty(self, faculty_id: int) -> List[Department]:
        """Get all departments in a faculty."""
        return self.session.query(Department).filter(Department.faculty_id == faculty_id).all()
    
    def code_exists(self, faculty_id: int, code: str, exclude_id: Optional[int] = None) -> bool:
        """Check if department code exists within a faculty."""
        query = self.session.query(Department).filter(
            Department.faculty_id == faculty_id,
            Department.code == code
        )
        if exclude_id:
            query = query.filter(Department.department_id != exclude_id)
        return query.first() is not None


class ProgrammeRepository(BaseRepository[Programme]):
    """Repository for Programme operations."""
    
    def __init__(self, session: Session):
        super().__init__(Programme, session)
    
    def get_by_department(self, department_id: int) -> List[Programme]:
        """Get all programmes in a department."""
        return self.session.query(Programme).filter(Programme.department_id == department_id).all()
    
    def code_exists(self, department_id: int, code: str, exclude_id: Optional[int] = None) -> bool:
        """Check if programme code exists within a department."""
        query = self.session.query(Programme).filter(
            Programme.department_id == department_id,
            Programme.code == code
        )
        if exclude_id:
            query = query.filter(Programme.programme_id != exclude_id)
        return query.first() is not None


class AcademicLevelRepository(BaseRepository[AcademicLevel]):
    """Repository for AcademicLevel operations."""
    
    def __init__(self, session: Session):
        super().__init__(AcademicLevel, session)
    
    def get_by_programme(self, programme_id: int) -> List[AcademicLevel]:
        """Get all levels for a programme."""
        return self.session.query(AcademicLevel).filter(AcademicLevel.programme_id == programme_id).all()
    
    def level_exists(self, programme_id: int, level_number: int, exclude_id: Optional[int] = None) -> bool:
        """Check if level number exists for a programme."""
        query = self.session.query(AcademicLevel).filter(
            AcademicLevel.programme_id == programme_id,
            AcademicLevel.level_number == level_number
        )
        if exclude_id:
            query = query.filter(AcademicLevel.level_id != exclude_id)
        return query.first() is not None


class AcademicSessionRepository(BaseRepository[AcademicSession]):
    """Repository for AcademicSession operations."""
    
    def __init__(self, session: Session):
        super().__init__(AcademicSession, session)
    
    def get_current(self) -> Optional[AcademicSession]:
        """Get the current academic session."""
        return self.session.query(AcademicSession).filter(AcademicSession.is_current == True).first()
    
    def set_current(self, session_id: int) -> bool:
        """Set a session as current (unset others)."""
        # Unset all current sessions
        self.session.query(AcademicSession).filter(AcademicSession.is_current == True).update({"is_current": False})
        # Set the new current session
        session = self.get_by_id(session_id)
        if session:
            session.is_current = True
            self.session.commit()
            return True
        return False
    
    def name_exists(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Check if session name exists."""
        query = self.session.query(AcademicSession).filter(AcademicSession.name == name)
        if exclude_id:
            query = query.filter(AcademicSession.session_id != exclude_id)
        return query.first() is not None


class SemesterRepository(BaseRepository[Semester]):
    """Repository for Semester operations."""
    
    def __init__(self, session: Session):
        super().__init__(Semester, session)
    
    def get_by_session(self, session_id: int) -> List[Semester]:
        """Get all semesters for a session."""
        return self.session.query(Semester).filter(Semester.session_id == session_id).order_by(Semester.number).all()
    
    def get_current(self) -> Optional[Semester]:
        """Get the current semester."""
        return self.session.query(Semester).filter(Semester.is_current == True).first()
    
    def set_current(self, semester_id: int) -> bool:
        """Set a semester as current (unset others)."""
        # Unset all current semesters
        self.session.query(Semester).filter(Semester.is_current == True).update({"is_current": False})
        # Set the new current semester
        semester = self.get_by_id(semester_id)
        if semester:
            semester.is_current = True
            self.session.commit()
            return True
        return False
    
    def number_exists(self, session_id: int, number: int, exclude_id: Optional[int] = None) -> bool:
        """Check if semester number exists for a session."""
        query = self.session.query(Semester).filter(
            Semester.session_id == session_id,
            Semester.number == number
        )
        if exclude_id:
            query = query.filter(Semester.semester_id != exclude_id)
        return query.first() is not None


class AcademicStructureService:
    """
    Service for managing academic structure (faculties, departments, programmes, etc.).
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.faculty_repo = FacultyRepository(session)
        self.department_repo = DepartmentRepository(session)
        self.programme_repo = ProgrammeRepository(session)
        self.level_repo = AcademicLevelRepository(session)
        self.session_repo = AcademicSessionRepository(session)
        self.semester_repo = SemesterRepository(session)
    
    # Faculty operations
    def create_faculty(self, data: Dict[str, Any]) -> Faculty:
        """Create a new faculty."""
        # Validate
        if not data.get("name"):
            raise ValidationError("Faculty name is required")
        if not data.get("code"):
            raise ValidationError("Faculty code is required")
        if not data.get("institution_id"):
            raise ValidationError("Institution ID is required")
        
        # Check for duplicates
        if self.faculty_repo.code_exists(data["code"]):
            raise DuplicateError(f"Faculty code '{data['code']}' already exists")
        
        faculty = Faculty(**data)
        return self.faculty_repo.create(faculty)
    
    def update_faculty(self, faculty_id: int, data: Dict[str, Any]) -> Faculty:
        """Update a faculty."""
        faculty = self.faculty_repo.get_by_id(faculty_id)
        if not faculty:
            raise NotFoundError(f"Faculty with ID {faculty_id} not found")
        
        # Check for duplicate code
        if "code" in data and data["code"] != faculty.code:
            if self.faculty_repo.code_exists(data["code"], exclude_id=faculty_id):
                raise DuplicateError(f"Faculty code '{data['code']}' already exists")
        
        # Update fields
        for key, value in data.items():
            if hasattr(faculty, key):
                setattr(faculty, key, value)
        
        return self.faculty_repo.update(faculty)
    
    def delete_faculty(self, faculty_id: int) -> bool:
        """Delete a faculty (soft delete recommended)."""
        faculty = self.faculty_repo.get_by_id(faculty_id)
        if not faculty:
            raise NotFoundError(f"Faculty with ID {faculty_id} not found")
        
        # Check if faculty has departments
        if faculty.departments:
            raise ValidationError("Cannot delete faculty with existing departments")
        
        return self.faculty_repo.delete(faculty_id)
    
    def get_faculty(self, faculty_id: int) -> Optional[Faculty]:
        """Get a faculty by ID."""
        return self.faculty_repo.get_by_id(faculty_id)
    
    def get_all_faculties(self, institution_id: Optional[int] = None) -> List[Faculty]:
        """Get all faculties."""
        if institution_id:
            return self.faculty_repo.get_by_institution(institution_id)
        return self.faculty_repo.get_all()
    
    # Department operations
    def create_department(self, data: Dict[str, Any]) -> Department:
        """Create a new department."""
        # Validate
        if not data.get("name"):
            raise ValidationError("Department name is required")
        if not data.get("code"):
            raise ValidationError("Department code is required")
        if not data.get("faculty_id"):
            raise ValidationError("Faculty ID is required")
        
        # Check faculty exists
        faculty = self.faculty_repo.get_by_id(data["faculty_id"])
        if not faculty:
            raise NotFoundError(f"Faculty with ID {data['faculty_id']} not found")
        
        # Check for duplicates
        if self.department_repo.code_exists(data["faculty_id"], data["code"]):
            raise DuplicateError(f"Department code '{data['code']}' already exists in this faculty")
        
        department = Department(**data)
        return self.department_repo.create(department)
    
    def update_department(self, department_id: int, data: Dict[str, Any]) -> Department:
        """Update a department."""
        department = self.department_repo.get_by_id(department_id)
        if not department:
            raise NotFoundError(f"Department with ID {department_id} not found")
        
        # Check for duplicate code
        if "code" in data and data["code"] != department.code:
            faculty_id = data.get("faculty_id", department.faculty_id)
            if self.department_repo.code_exists(faculty_id, data["code"], exclude_id=department_id):
                raise DuplicateError(f"Department code '{data['code']}' already exists in this faculty")
        
        # Update fields
        for key, value in data.items():
            if hasattr(department, key):
                setattr(department, key, value)
        
        return self.department_repo.update(department)
    
    def delete_department(self, department_id: int) -> bool:
        """Delete a department (soft delete recommended)."""
        department = self.department_repo.get_by_id(department_id)
        if not department:
            raise NotFoundError(f"Department with ID {department_id} not found")
        
        # Check if department has programmes or courses
        if department.programmes or department.courses:
            raise ValidationError("Cannot delete department with existing programmes or courses")
        
        return self.department_repo.delete(department_id)
    
    def get_department(self, department_id: int) -> Optional[Department]:
        """Get a department by ID."""
        return self.department_repo.get_by_id(department_id)
    
    def get_departments_by_faculty(self, faculty_id: int) -> List[Department]:
        """Get all departments in a faculty."""
        return self.department_repo.get_by_faculty(faculty_id)
    
    # Programme operations
    def create_programme(self, data: Dict[str, Any]) -> Programme:
        """Create a new programme."""
        # Validate
        if not data.get("name"):
            raise ValidationError("Programme name is required")
        if not data.get("code"):
            raise ValidationError("Programme code is required")
        if not data.get("department_id"):
            raise ValidationError("Department ID is required")
        if not data.get("duration_years"):
            raise ValidationError("Duration years is required")
        
        # Check department exists
        department = self.department_repo.get_by_id(data["department_id"])
        if not department:
            raise NotFoundError(f"Department with ID {data['department_id']} not found")
        
        # Check for duplicates
        if self.programme_repo.code_exists(data["department_id"], data["code"]):
            raise DuplicateError(f"Programme code '{data['code']}' already exists in this department")
        
        programme = Programme(**data)
        return self.programme_repo.create(programme)
    
    def update_programme(self, programme_id: int, data: Dict[str, Any]) -> Programme:
        """Update a programme."""
        programme = self.programme_repo.get_by_id(programme_id)
        if not programme:
            raise NotFoundError(f"Programme with ID {programme_id} not found")
        
        # Check for duplicate code
        if "code" in data and data["code"] != programme.code:
            department_id = data.get("department_id", programme.department_id)
            if self.programme_repo.code_exists(department_id, data["code"], exclude_id=programme_id):
                raise DuplicateError(f"Programme code '{data['code']}' already exists in this department")
        
        # Update fields
        for key, value in data.items():
            if hasattr(programme, key):
                setattr(programme, key, value)
        
        return self.programme_repo.update(programme)
    
    def delete_programme(self, programme_id: int) -> bool:
        """Delete a programme (soft delete recommended)."""
        programme = self.programme_repo.get_by_id(programme_id)
        if not programme:
            raise NotFoundError(f"Programme with ID {programme_id} not found")
        
        # Check if programme has students or courses
        if programme.students or programme.courses:
            raise ValidationError("Cannot delete programme with existing students or courses")
        
        return self.programme_repo.delete(programme_id)
    
    def get_programme(self, programme_id: int) -> Optional[Programme]:
        """Get a programme by ID."""
        return self.programme_repo.get_by_id(programme_id)
    
    def get_programmes_by_department(self, department_id: int) -> List[Programme]:
        """Get all programmes in a department."""
        return self.programme_repo.get_by_department(department_id)
    
    # Academic Level operations
    def create_level(self, data: Dict[str, Any]) -> AcademicLevel:
        """Create a new academic level."""
        # Validate
        if not data.get("programme_id"):
            raise ValidationError("Programme ID is required")
        if not data.get("level_number"):
            raise ValidationError("Level number is required")
        if not data.get("name"):
            raise ValidationError("Level name is required")
        
        # Check programme exists
        programme = self.programme_repo.get_by_id(data["programme_id"])
        if not programme:
            raise NotFoundError(f"Programme with ID {data['programme_id']} not found")
        
        # Check for duplicates
        if self.level_repo.level_exists(data["programme_id"], data["level_number"]):
            raise DuplicateError(f"Level {data['level_number']} already exists for this programme")
        
        level = AcademicLevel(**data)
        return self.level_repo.create(level)
    
    def update_level(self, level_id: int, data: Dict[str, Any]) -> AcademicLevel:
        """Update an academic level."""
        level = self.level_repo.get_by_id(level_id)
        if not level:
            raise NotFoundError(f"Academic level with ID {level_id} not found")
        
        # Check for duplicate level number
        if "level_number" in data and data["level_number"] != level.level_number:
            programme_id = data.get("programme_id", level.programme_id)
            if self.level_repo.level_exists(programme_id, data["level_number"], exclude_id=level_id):
                raise DuplicateError(f"Level {data['level_number']} already exists for this programme")
        
        # Update fields
        for key, value in data.items():
            if hasattr(level, key):
                setattr(level, key, value)
        
        return self.level_repo.update(level)
    
    def delete_level(self, level_id: int) -> bool:
        """Delete an academic level."""
        level = self.level_repo.get_by_id(level_id)
        if not level:
            raise NotFoundError(f"Academic level with ID {level_id} not found")
        
        # Check if level has students or courses
        if level.students or level.courses:
            raise ValidationError("Cannot delete level with existing students or courses")
        
        return self.level_repo.delete(level_id)
    
    def get_level(self, level_id: int) -> Optional[AcademicLevel]:
        """Get an academic level by ID."""
        return self.level_repo.get_by_id(level_id)
    
    def get_levels_by_programme(self, programme_id: int) -> List[AcademicLevel]:
        """Get all levels for a programme."""
        return self.level_repo.get_by_programme(programme_id)
    
    # Academic Session operations
    def create_session(self, data: Dict[str, Any]) -> AcademicSession:
        """Create a new academic session."""
        # Validate
        if not data.get("name"):
            raise ValidationError("Session name is required")
        if not data.get("institution_id"):
            raise ValidationError("Institution ID is required")
        
        # Check for duplicates
        if self.session_repo.name_exists(data["name"]):
            raise DuplicateError(f"Session name '{data['name']}' already exists")
        
        session = AcademicSession(**data)
        return self.session_repo.create(session)
    
    def update_session(self, session_id: int, data: Dict[str, Any]) -> AcademicSession:
        """Update an academic session."""
        session = self.session_repo.get_by_id(session_id)
        if not session:
            raise NotFoundError(f"Academic session with ID {session_id} not found")
        
        # Check for duplicate name
        if "name" in data and data["name"] != session.name:
            if self.session_repo.name_exists(data["name"], exclude_id=session_id):
                raise DuplicateError(f"Session name '{data['name']}' already exists")
        
        # Update fields
        for key, value in data.items():
            if hasattr(session, key):
                setattr(session, key, value)
        
        return self.session_repo.update(session)
    
    def delete_session(self, session_id: int) -> bool:
        """Delete an academic session."""
        session = self.session_repo.get_by_id(session_id)
        if not session:
            raise NotFoundError(f"Academic session with ID {session_id} not found")
        
        # Check if session has semesters or results
        if session.semesters:
            raise ValidationError("Cannot delete session with existing semesters")
        
        return self.session_repo.delete(session_id)
    
    def get_session(self, session_id: int) -> Optional[AcademicSession]:
        """Get an academic session by ID."""
        return self.session_repo.get_by_id(session_id)
    
    def get_all_sessions(self) -> List[AcademicSession]:
        """Get all academic sessions."""
        return self.session_repo.get_all()
    
    def get_current_session(self) -> Optional[AcademicSession]:
        """Get the current academic session."""
        return self.session_repo.get_current()
    
    def set_current_session(self, session_id: int) -> bool:
        """Set a session as current."""
        return self.session_repo.set_current(session_id)
    
    # Semester operations
    def create_semester(self, data: Dict[str, Any]) -> Semester:
        """Create a new semester."""
        # Validate
        if not data.get("session_id"):
            raise ValidationError("Session ID is required")
        if not data.get("name"):
            raise ValidationError("Semester name is required")
        if not data.get("number"):
            raise ValidationError("Semester number is required")
        
        # Check session exists
        session = self.session_repo.get_by_id(data["session_id"])
        if not session:
            raise NotFoundError(f"Academic session with ID {data['session_id']} not found")
        
        # Check for duplicates
        if self.semester_repo.number_exists(data["session_id"], data["number"]):
            raise DuplicateError(f"Semester {data['number']} already exists for this session")
        
        semester = Semester(**data)
        return self.semester_repo.create(semester)
    
    def update_semester(self, semester_id: int, data: Dict[str, Any]) -> Semester:
        """Update a semester."""
        semester = self.semester_repo.get_by_id(semester_id)
        if not semester:
            raise NotFoundError(f"Semester with ID {semester_id} not found")
        
        # Check for duplicate number
        if "number" in data and data["number"] != semester.number:
            session_id = data.get("session_id", semester.session_id)
            if self.semester_repo.number_exists(session_id, data["number"], exclude_id=semester_id):
                raise DuplicateError(f"Semester {data['number']} already exists for this session")
        
        # Update fields
        for key, value in data.items():
            if hasattr(semester, key):
                setattr(semester, key, value)
        
        return self.semester_repo.update(semester)
    
    def delete_semester(self, semester_id: int) -> bool:
        """Delete a semester."""
        semester = self.semester_repo.get_by_id(semester_id)
        if not semester:
            raise NotFoundError(f"Semester with ID {semester_id} not found")
        
        return self.semester_repo.delete(semester_id)
    
    def get_semester(self, semester_id: int) -> Optional[Semester]:
        """Get a semester by ID."""
        return self.semester_repo.get_by_id(semester_id)
    
    def get_semesters_by_session(self, session_id: int) -> List[Semester]:
        """Get all semesters for a session."""
        return self.semester_repo.get_by_session(session_id)
    
    def get_current_semester(self) -> Optional[Semester]:
        """Get the current semester."""
        return self.semester_repo.get_current()
    
    def set_current_semester(self, semester_id: int) -> bool:
        """Set a semester as current."""
        return self.semester_repo.set_current(semester_id)
