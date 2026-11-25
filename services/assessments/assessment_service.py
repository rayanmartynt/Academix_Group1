"""
Assessment management service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models.assessment import Assessment
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from repositories.base_repository import BaseRepository
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class AssessmentRepository(BaseRepository[Assessment]):
    """Repository for Assessment operations."""
    
    def __init__(self, session: Session):
        super().__init__(Assessment, session)
    
    def get_by_course(self, course_id: int, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all assessments for a course."""
        return self.session.query(Assessment).filter(
            Assessment.course_id == course_id
        ).offset(skip).limit(limit).all()
    
    def get_by_session_semester(self, session_id: int, semester_id: int, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all assessments for a session/semester."""
        return self.session.query(Assessment).filter(
            Assessment.session_id == session_id,
            Assessment.semester_id == semester_id
        ).offset(skip).limit(limit).all()
    
    def get_by_type(self, assessment_type: str, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all assessments of a specific type."""
        return self.session.query(Assessment).filter(
            Assessment.type == assessment_type
        ).offset(skip).limit(limit).all()
    
    def assessment_exists(self, course_id: int, session_id: int, semester_id: int, assessment_type: str, name: str) -> bool:
        """Check if an assessment already exists."""
        return self.session.query(Assessment).filter(
            Assessment.course_id == course_id,
            Assessment.session_id == session_id,
            Assessment.semester_id == semester_id,
            Assessment.type == assessment_type,
            Assessment.name == name
        ).first() is not None


class AssessmentService:
    """
    Service for assessment management operations.
    """
    
    # Valid assessment types
    ASSESSMENT_TYPES = [
        "Test", "Assignment", "Project", "Final Examination", "Practical", "Quiz"
    ]
    
    def __init__(self, session: Session):
        self.session = session
        self.assessment_repo = AssessmentRepository(session)
    
    def create_assessment(self, data: Dict[str, Any]) -> Assessment:
        """
        Create a new assessment.
        """
        # Validate required fields
        required_fields = ["course_id", "session_id", "semester_id", "type", "name", "max_score", "weight"]
        for field in required_fields:
            if not data.get(field):
                raise ValidationError(f"{field.replace('_', ' ').title()} is required")
        
        # Validate assessment type
        if data["type"] not in self.ASSESSMENT_TYPES:
            raise ValidationError(f"Invalid assessment type. Must be one of: {', '.join(self.ASSESSMENT_TYPES)}")
        
        # Validate max score
        if data["max_score"] <= 0:
            raise ValidationError("Maximum score must be positive")
        
        # Validate weight
        if data["weight"] < 0 or data["weight"] > 100:
            raise ValidationError("Weight must be between 0 and 100")
        
        # Validate course exists
        course = self.session.query(Course).filter(Course.course_id == data["course_id"]).first()
        if not course:
            raise NotFoundError(f"Course with ID {data['course_id']} not found")
        
        # Validate session exists
        session = self.session.query(AcademicSession).filter(AcademicSession.session_id == data["session_id"]).first()
        if not session:
            raise NotFoundError(f"Academic session with ID {data['session_id']} not found")
        
        # Validate semester exists
        semester = self.session.query(Semester).filter(Semester.semester_id == data["semester_id"]).first()
        if not semester:
            raise NotFoundError(f"Semester with ID {data['semester_id']} not found")
        
        # Check for duplicate assessment
        if self.assessment_repo.assessment_exists(
            data["course_id"],
            data["session_id"],
            data["semester_id"],
            data["type"],
            data["name"]
        ):
            raise DuplicateError(f"Assessment '{data['name']}' of type '{data['type']}' already exists for this course/session/semester")
        
        # Validate total weight for course/session/semester doesn't exceed 100%
        existing_assessments = self.assessment_repo.get_by_course(
            data["course_id"], skip=0, limit=1000
        )
        existing_weight = sum(a.weight or 0 for a in existing_assessments 
                             if a.session_id == data["session_id"] and a.semester_id == data["semester_id"])
        new_weight = data["weight"]
        
        if existing_weight + new_weight > 100:
            raise ValidationError(f"Total assessment weight would exceed 100%. Current: {existing_weight}%, New: {new_weight}%")
        
        valid = {"course_id", "session_id", "semester_id", "type", "name",
                 "max_score", "weight", "assessment_date", "status"}
        assessment = Assessment(**{k: v for k, v in data.items() if k in valid})
        return self.assessment_repo.create(assessment)
    
    def update_assessment(self, assessment_id: int, data: Dict[str, Any]) -> Assessment:
        """
        Update an assessment.
        """
        assessment = self.assessment_repo.get_by_id(assessment_id)
        if not assessment:
            raise NotFoundError(f"Assessment with ID {assessment_id} not found")
        
        # Validate assessment type if provided
        if "type" in data:
            if data["type"] not in self.ASSESSMENT_TYPES:
                raise ValidationError(f"Invalid assessment type. Must be one of: {', '.join(self.ASSESSMENT_TYPES)}")
        
        # Validate max score if provided
        if "max_score" in data and data["max_score"] <= 0:
            raise ValidationError("Maximum score must be positive")
        
        # Validate weight if provided
        if "weight" in data:
            if data["weight"] < 0 or data["weight"] > 100:
                raise ValidationError("Weight must be between 0 and 100")
        
        # Validate total weight if weight is being updated
        if "weight" in data and data["weight"] != assessment.weight:
            existing_assessments = self.assessment_repo.get_by_course(
                assessment.course_id, skip=0, limit=1000
            )
            existing_weight = sum(a.weight or 0 for a in existing_assessments 
                                 if a.session_id == assessment.session_id 
                                 and a.semester_id == assessment.semester_id 
                                 and a.assessment_id != assessment_id)
            new_weight = data["weight"]
            
            if existing_weight + new_weight > 100:
                raise ValidationError(f"Total assessment weight would exceed 100%. Current: {existing_weight}%, New: {new_weight}%")
        
        # Update fields
        for key, value in data.items():
            if hasattr(assessment, key):
                setattr(assessment, key, value)
        
        return self.assessment_repo.update(assessment)
    
    def delete_assessment(self, assessment_id: int) -> bool:
        """
        Delete an assessment.
        """
        assessment = self.assessment_repo.get_by_id(assessment_id)
        if not assessment:
            raise NotFoundError(f"Assessment with ID {assessment_id} not found")
        
        # Check if scores exist
        if assessment.scores:
            raise ValidationError("Cannot delete assessment with existing scores")
        
        return self.assessment_repo.delete(assessment_id)
    
    def get_assessment(self, assessment_id: int) -> Optional[Assessment]:
        """Get an assessment by ID."""
        return self.assessment_repo.get_by_id(assessment_id)
    
    def get_assessments_by_course(self, course_id: int, session_id: Optional[int] = None, semester_id: Optional[int] = None) -> List[Assessment]:
        """Get all assessments for a course."""
        assessments = self.assessment_repo.get_by_course(course_id)
        
        if session_id:
            assessments = [a for a in assessments if a.session_id == session_id]
        if semester_id:
            assessments = [a for a in assessments if a.semester_id == semester_id]
        
        return assessments
    
    def get_assessments_by_session_semester(self, session_id: int, semester_id: int) -> List[Assessment]:
        """Get all assessments for a session/semester."""
        return self.assessment_repo.get_by_session_semester(session_id, semester_id)
    
    def get_assessments_by_type(self, assessment_type: str) -> List[Assessment]:
        """Get all assessments of a specific type."""
        return self.assessment_repo.get_by_type(assessment_type)
    
    def get_all_assessments(self, skip: int = 0, limit: int = 100) -> List[Assessment]:
        """Get all assessments with pagination."""
        return self.assessment_repo.get_all(skip, limit)
    
    def get_assessment_count(self) -> int:
        """Get total number of assessments."""
        return self.assessment_repo.count()
    
    def get_assessment_weight_summary(self, course_id: int, session_id: int, semester_id: int) -> Dict[str, Any]:
        """
        Get assessment weight summary for a course/session/semester.
        """
        assessments = self.assessment_repo.get_by_course(course_id)
        relevant_assessments = [a for a in assessments 
                               if a.session_id == session_id and a.semester_id == semester_id]
        
        total_weight = sum(a.weight or 0 for a in relevant_assessments)
        weight_by_type = {}
        
        for assessment in relevant_assessments:
            assessment_type = assessment.type
            weight_by_type[assessment_type] = weight_by_type.get(assessment_type, 0) + (assessment.weight or 0)
        
        return {
            "total_weight": total_weight,
            "assessment_count": len(relevant_assessments),
            "weight_by_type": weight_by_type,
            "remaining_weight": 100 - total_weight
        }
    
    def validate_assessment_weights(self, course_id: int, session_id: int, semester_id: int) -> Dict[str, Any]:
        """
        Validate that assessment weights are properly configured.
        """
        summary = self.get_assessment_weight_summary(course_id, session_id, semester_id)
        
        issues = []
        if summary["total_weight"] == 0:
            issues.append("No assessment weights configured")
        elif summary["total_weight"] < 100:
            issues.append(f"Total assessment weight is {summary['total_weight']}%, should be 100%")
        elif summary["total_weight"] > 100:
            issues.append(f"Total assessment weight is {summary['total_weight']}%, exceeds 100%")
        
        # Check for assessments without weights
        assessments = self.assessment_repo.get_by_course(course_id)
        relevant_assessments = [a for a in assessments 
                               if a.session_id == session_id and a.semester_id == semester_id]
        
        for assessment in relevant_assessments:
            if not assessment.weight or assessment.weight == 0:
                issues.append(f"Assessment '{assessment.name}' has no weight configured")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "summary": summary
        }
