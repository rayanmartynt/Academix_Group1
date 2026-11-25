"""
Assessment score service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models.assessment_score import AssessmentScore
from database.models.assessment import Assessment
from database.models.course_registration import CourseRegistration
from database.models.student import Student
from repositories.base_repository import BaseRepository
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class AssessmentScoreRepository(BaseRepository[AssessmentScore]):
    """Repository for AssessmentScore operations."""
    
    def __init__(self, session: Session):
        super().__init__(AssessmentScore, session)
    
    def get_by_assessment(self, assessment_id: int, skip: int = 0, limit: int = 100) -> List[AssessmentScore]:
        """Get all scores for an assessment."""
        return self.session.query(AssessmentScore).filter(
            AssessmentScore.assessment_id == assessment_id
        ).offset(skip).limit(limit).all()
    
    def get_by_registration(self, registration_id: int) -> List[AssessmentScore]:
        """Get all scores for a registration."""
        return self.session.query(AssessmentScore).filter(
            AssessmentScore.registration_id == registration_id
        ).all()
    
    def get_by_student_assessment(self, student_id: int, assessment_id: int) -> Optional[AssessmentScore]:
        """Get score for a specific student and assessment."""
        return self.session.query(AssessmentScore).join(CourseRegistration).filter(
            CourseRegistration.student_id == student_id,
            AssessmentScore.assessment_id == assessment_id
        ).first()
    
    def score_exists(self, assessment_id: int, registration_id: int) -> bool:
        """Check if a score already exists."""
        return self.session.query(AssessmentScore).filter(
            AssessmentScore.assessment_id == assessment_id,
            AssessmentScore.registration_id == registration_id
        ).first() is not None


class AssessmentScoreService:
    """
    Service for assessment score management operations.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.score_repo = AssessmentScoreRepository(session)
    
    def enter_score(self, data: Dict[str, Any], entered_by: int) -> AssessmentScore:
        """
        Enter a score for a student assessment.
        """
        # Validate required fields (score may legitimately be 0)
        required_fields = ["assessment_id", "registration_id"]
        for field in required_fields:
            if not data.get(field):
                raise ValidationError(f"{field.replace('_', ' ').title()} is required")
        if data.get("score") is None:
            raise ValidationError("Score is required")
        
        # Validate assessment exists
        assessment = self.session.query(Assessment).filter(Assessment.assessment_id == data["assessment_id"]).first()
        if not assessment:
            raise NotFoundError(f"Assessment with ID {data['assessment_id']} not found")
        
        # Validate registration exists
        registration = self.session.query(CourseRegistration).filter(
            CourseRegistration.registration_id == data["registration_id"]
        ).first()
        if not registration:
            raise NotFoundError(f"Registration with ID {data['registration_id']} not found")
        
        # Validate that registration is for the same course
        if registration.course_id != assessment.course_id:
            raise ValidationError("Registration is not for this assessment's course")
        
        # Validate score range
        if data["score"] < 0 or data["score"] > assessment.max_score:
            raise ValidationError(f"Score must be between 0 and {assessment.max_score}")
        
        # Check for duplicate score
        if self.score_repo.score_exists(data["assessment_id"], data["registration_id"]):
            raise DuplicateError("Score already exists for this student and assessment")
        
        # Create score
        score_data = {
            "assessment_id": data["assessment_id"],
            "registration_id": data["registration_id"],
            "score": data["score"],
            "entered_by": entered_by
        }
        
        score = AssessmentScore(**score_data)
        return self.score_repo.create(score)
    
    def bulk_enter_scores(self, scores: List[Dict[str, Any]], entered_by: int) -> Dict[str, Any]:
        """
        Enter multiple scores at once.
        """
        results = {
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        for idx, score_data in enumerate(scores, start=1):
            try:
                self.enter_score(score_data, entered_by)
                results["success"] += 1
            except Exception as e:
                results["errors"].append(f"Score {idx}: {str(e)}")
                results["failed"] += 1
        
        return results
    
    def update_score(self, score_id: int, data: Dict[str, Any]) -> AssessmentScore:
        """
        Update an assessment score.
        """
        score = self.score_repo.get_by_id(score_id)
        if not score:
            raise NotFoundError(f"Score with ID {score_id} not found")
        
        # Validate score range
        if "score" in data:
            assessment = self.session.query(Assessment).filter(
                Assessment.assessment_id == score.assessment_id
            ).first()
            if assessment:
                if data["score"] < 0 or data["score"] > assessment.max_score:
                    raise ValidationError(f"Score must be between 0 and {assessment.max_score}")
        
        # Update fields
        for key, value in data.items():
            if hasattr(score, key) and key != "assessment_id" and key != "registration_id":
                setattr(score, key, value)
        
        return self.score_repo.update(score)
    
    def delete_score(self, score_id: int) -> bool:
        """
        Delete an assessment score.
        """
        score = self.score_repo.get_by_id(score_id)
        if not score:
            raise NotFoundError(f"Score with ID {score_id} not found")
        
        return self.score_repo.delete(score_id)
    
    def get_score(self, score_id: int) -> Optional[AssessmentScore]:
        """Get a score by ID."""
        return self.score_repo.get_by_id(score_id)
    
    def get_scores_by_assessment(self, assessment_id: int) -> List[AssessmentScore]:
        """Get all scores for an assessment."""
        return self.score_repo.get_by_assessment(assessment_id)
    
    def get_scores_by_registration(self, registration_id: int) -> List[AssessmentScore]:
        """Get all scores for a registration."""
        return self.score_repo.get_by_registration(registration_id)
    
    def get_score_by_student_assessment(self, student_id: int, assessment_id: int) -> Optional[AssessmentScore]:
        """Get score for a specific student and assessment."""
        return self.score_repo.get_by_student_assessment(student_id, assessment_id)
    
    def get_assessment_score_summary(self, assessment_id: int) -> Dict[str, Any]:
        """
        Get score summary for an assessment.
        """
        scores = self.score_repo.get_by_assessment(assessment_id)
        
        if not scores:
            return {
                "total_students": 0,
                "scores_entered": 0,
                "average_score": 0,
                "highest_score": 0,
                "lowest_score": 0,
                "pass_rate": 0
            }
        
        score_values = [s.score for s in scores if s.score is not None]
        
        if not score_values:
            return {
                "total_students": len(scores),
                "scores_entered": 0,
                "average_score": 0,
                "highest_score": 0,
                "lowest_score": 0,
                "pass_rate": 0
            }
        
        assessment = self.session.query(Assessment).filter(
            Assessment.assessment_id == assessment_id
        ).first()
        
        max_score = assessment.max_score if assessment else 100
        passing_score = max_score * 0.5  # 50% passing threshold
        
        passed = sum(1 for score in score_values if score >= passing_score)
        
        return {
            "total_students": len(scores),
            "scores_entered": len(score_values),
            "average_score": sum(score_values) / len(score_values),
            "highest_score": max(score_values),
            "lowest_score": min(score_values),
            "pass_rate": (passed / len(score_values) * 100) if score_values else 0
        }
    
    def get_student_assessment_scores(self, student_id: int, course_id: int, session_id: int, semester_id: int) -> List[Dict[str, Any]]:
        """
        Get all assessment scores for a student in a course/session/semester.
        """
        # Get registration
        registration = self.session.query(CourseRegistration).filter(
            CourseRegistration.student_id == student_id,
            CourseRegistration.course_id == course_id,
            CourseRegistration.session_id == session_id,
            CourseRegistration.semester_id == semester_id
        ).first()
        
        if not registration:
            return []
        
        # Get all scores for this registration
        scores = self.score_repo.get_by_registration(registration.registration_id)
        
        result = []
        for score in scores:
            assessment = self.session.query(Assessment).filter(
                Assessment.assessment_id == score.assessment_id
            ).first()
            
            if assessment:
                result.append({
                    "assessment": assessment,
                    "score": score,
                    "percentage": (score.score / assessment.max_score * 100) if assessment.max_score > 0 else 0
                })
        
        return result
    
    def validate_score_entry(self, assessment_id: int, registration_id: int, score: float) -> Dict[str, Any]:
        """
        Validate score entry before saving.
        """
        issues = []
        
        # Check assessment exists
        assessment = self.session.query(Assessment).filter(Assessment.assessment_id == assessment_id).first()
        if not assessment:
            issues.append("Assessment not found")
            return {"valid": False, "issues": issues}
        
        # Check registration exists
        registration = self.session.query(CourseRegistration).filter(
            CourseRegistration.registration_id == registration_id
        ).first()
        if not registration:
            issues.append("Registration not found")
            return {"valid": False, "issues": issues}
        
        # Check course match
        if registration.course_id != assessment.course_id:
            issues.append("Registration is not for this assessment's course")
        
        # Check score range
        if score < 0:
            issues.append("Score cannot be negative")
        if score > assessment.max_score:
            issues.append(f"Score cannot exceed maximum score of {assessment.max_score}")
        
        # Check for duplicate
        if self.score_repo.score_exists(assessment_id, registration_id):
            issues.append("Score already exists for this student and assessment")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues
        }
    
    def import_scores_from_csv(self, csv_data: List[Dict[str, Any]], entered_by: int) -> Dict[str, Any]:
        """
        Import scores from CSV data.
        """
        results = {
            "success": 0,
            "failed": 0,
            "errors": []
        }
        
        for row_idx, row in enumerate(csv_data, start=1):
            try:
                # Validate required fields
                required = ["assessment_id", "registration_id", "score"]
                missing = [field for field in required if not row.get(field)]
                if missing:
                    results["errors"].append(f"Row {row_idx}: Missing fields: {', '.join(missing)}")
                    results["failed"] += 1
                    continue
                
                # Create score
                self.enter_score({
                    "assessment_id": int(row["assessment_id"]),
                    "registration_id": int(row["registration_id"]),
                    "score": float(row["score"])
                }, entered_by)
                results["success"] += 1
                
            except Exception as e:
                results["errors"].append(f"Row {row_idx}: {str(e)}")
                results["failed"] += 1
        
        return results
    
    def export_scores_to_csv(self, scores: List[AssessmentScore]) -> List[Dict[str, Any]]:
        """
        Export scores to CSV format.
        """
        csv_data = []
        for score in scores:
            assessment = self.session.query(Assessment).filter(
                Assessment.assessment_id == score.assessment_id
            ).first()
            registration = self.session.query(CourseRegistration).filter(
                CourseRegistration.registration_id == score.registration_id
            ).first()
            student = self.session.query(Student).filter(
                Student.student_id == registration.student_id
            ).first() if registration else None
            
            csv_data.append({
                "score_id": score.score_id,
                "assessment_id": score.assessment_id,
                "assessment_name": assessment.name if assessment else "",
                "assessment_type": assessment.type if assessment else "",
                "max_score": assessment.max_score if assessment else "",
                "registration_id": score.registration_id,
                "student_number": student.student_number if student else "",
                "student_name": student.full_name if student else "",
                "score": score.score,
                "percentage": (score.score / assessment.max_score * 100) if assessment and assessment.max_score > 0 else 0
            })
        
        return csv_data
