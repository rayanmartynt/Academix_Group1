"""
Result calculation engine.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models.course_result import CourseResult
from database.models.course_registration import CourseRegistration
from database.models.assessment import Assessment
from database.models.assessment_score import AssessmentScore
from database.models.course import Course
from database.models.student import Student
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from services.grading.grading_service import GradingService
from utils.exceptions import ValidationError, NotFoundError
import logging

logger = logging.getLogger(__name__)


class ResultCalculationEngine:
    """
    Engine for calculating course results from assessment scores.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.grading_service = GradingService(session)
    
    def calculate_course_result(self, registration_id: int) -> Dict[str, Any]:
        """
        Calculate result for a single course registration.
        """
        # Get registration
        registration = self.session.query(CourseRegistration).filter(
            CourseRegistration.registration_id == registration_id
        ).first()
        
        if not registration:
            raise NotFoundError(f"Registration with ID {registration_id} not found")
        
        # Get course
        course = self.session.query(Course).filter(Course.course_id == registration.course_id).first()
        if not course:
            raise NotFoundError(f"Course not found for registration")
        
        # Get session and semester
        session = self.session.query(AcademicSession).filter(
            AcademicSession.session_id == registration.session_id
        ).first()
        semester = self.session.query(Semester).filter(
            Semester.semester_id == registration.semester_id
        ).first()
        
        # Get all assessments for this course/session/semester
        assessments = self.session.query(Assessment).filter(
            Assessment.course_id == course.course_id,
            Assessment.session_id == registration.session_id,
            Assessment.semester_id == registration.semester_id
        ).all()
        
        if not assessments:
            raise ValidationError("No assessments found for this course/session/semester")
        
        # Validate assessment weights
        total_weight = sum(a.weight or 0 for a in assessments)
        if total_weight != 100:
            raise ValidationError(f"Assessment weights must total 100%. Current total: {total_weight}%")
        
        # Calculate weighted score
        total_weighted_score = 0
        total_max_weighted_score = 0
        assessment_details = []
        
        for assessment in assessments:
            # Get score for this assessment
            score = self.session.query(AssessmentScore).filter(
                AssessmentScore.assessment_id == assessment.assessment_id,
                AssessmentScore.registration_id == registration_id
            ).first()
            
            if not score or score.score is None:
                raise ValidationError(f"Missing score for assessment '{assessment.name}'")
            
            # Calculate percentage for this assessment
            assessment_percentage = (score.score / assessment.max_score * 100) if assessment.max_score > 0 else 0
            
            # Calculate weighted contribution
            weighted_score = assessment_percentage * (assessment.weight or 0) / 100
            
            total_weighted_score += weighted_score
            total_max_weighted_score += (assessment.weight or 0)
            
            assessment_details.append({
                "assessment_id": assessment.assessment_id,
                "assessment_name": assessment.name,
                "assessment_type": assessment.type,
                "max_score": assessment.max_score,
                "score": score.score,
                "percentage": assessment_percentage,
                "weight": assessment.weight,
                "weighted_score": weighted_score
            })
        
        # Final percentage
        final_percentage = total_weighted_score if total_max_weighted_score > 0 else 0
        
        # Calculate grade
        grade_info = self.grading_service.calculate_grade(final_percentage)
        
        # Get current grading policy
        policy = self.grading_service.get_current_policy()
        
        return {
            "registration_id": registration_id,
            "session_id": registration.session_id,
            "semester_id": registration.semester_id,
            "total_score": total_weighted_score,
            "grade_symbol": grade_info["grade_symbol"],
            "grade_points": grade_info["grade_points"],
            "credit_units": course.credit_units,
            "policy_id": policy.policy_id if policy else None,
            "status": "Draft",
            "_percentage": final_percentage,
            "_assessment_details": assessment_details
        }
    
    def _determine_result_status(self, registration: CourseRegistration, percentage: float, grade_info: Dict[str, Any]) -> str:
        """
        Determine result status (GNS, DNA, DNS, or normal grade).
        """
        # Check for special conditions
        # GNS = Grade Not Submitted (missing scores)
        # DNA = Did Not Attend (no scores submitted)
        # DNS = Did Not Sit (registered but didn't sit exam)
        
        # For now, return the grade symbol as status
        # In a real implementation, this would check for special conditions
        return grade_info["grade_symbol"]
    
    def calculate_all_results_for_course(self, course_id: int, session_id: int, semester_id: int) -> List[Dict[str, Any]]:
        """
        Calculate results for all registrations in a course/session/semester.
        """
        # Get all registrations for this course/session/semester
        registrations = self.session.query(CourseRegistration).filter(
            CourseRegistration.course_id == course_id,
            CourseRegistration.session_id == session_id,
            CourseRegistration.semester_id == semester_id,
            CourseRegistration.status == "Registered"
        ).all()
        
        results = []
        errors = []
        
        for registration in registrations:
            try:
                result = self.calculate_course_result(registration.registration_id)
                results.append(result)
            except Exception as e:
                errors.append({
                    "registration_id": registration.registration_id,
                    "error": str(e)
                })
        
        return {
            "results": results,
            "errors": errors,
            "total_processed": len(registrations),
            "successful": len(results),
            "failed": len(errors)
        }
    
    def save_course_result(self, result_data: Dict[str, Any]) -> CourseResult:
        """
        Save a calculated result to the database.
        """
        # Strip internal keys before saving
        result_data = {k: v for k, v in result_data.items() if not k.startswith("_")}
        
        # Check if result already exists
        existing = self.session.query(CourseResult).filter(
            CourseResult.registration_id == result_data["registration_id"]
        ).first()
        
        if existing:
            # Update existing result
            for key, value in result_data.items():
                if hasattr(existing, key) and key != "registration_id":
                    setattr(existing, key, value)
            self.session.commit()
            return existing
        else:
            # Create new result
            result = CourseResult(**result_data)
            self.session.add(result)
            self.session.commit()
            return result
    
    def calculate_and_save_results(self, course_id: int, session_id: int, semester_id: int) -> Dict[str, Any]:
        """
        Calculate and save results for all registrations in a course.
        """
        calculation_result = self.calculate_all_results_for_course(course_id, session_id, semester_id)
        
        saved_results = []
        save_errors = []
        
        for result_data in calculation_result["results"]:
            try:
                saved_result = self.save_course_result(result_data)
                saved_results.append(saved_result)
            except Exception as e:
                save_errors.append({
                    "registration_id": result_data["registration_id"],
                    "error": str(e)
                })
        
        return {
            "calculated": calculation_result["successful"],
            "saved": len(saved_results),
            "errors": calculation_result["errors"] + save_errors,
            "total": calculation_result["total_processed"]
        }
    
    def get_course_results(self, course_id: int, session_id: int, semester_id: int) -> List[CourseResult]:
        """
        Get all results for a course/session/semester.
        """
        return self.session.query(CourseResult).join(
            CourseRegistration,
            CourseResult.registration_id == CourseRegistration.registration_id
        ).filter(
            CourseRegistration.course_id == course_id,
            CourseRegistration.session_id == session_id,
            CourseRegistration.semester_id == semester_id
        ).all()
    
    def get_student_results(self, student_id: int, session_id: int, semester_id: int) -> List[CourseResult]:
        """
        Get all results for a student in a session/semester.
        """
        return self.session.query(CourseResult).join(
            CourseRegistration,
            CourseResult.registration_id == CourseRegistration.registration_id
        ).filter(
            CourseRegistration.student_id == student_id,
            CourseRegistration.session_id == session_id,
            CourseRegistration.semester_id == semester_id
        ).all()
    
    def calculate_student_gpa(self, student_id: int, session_id: int, semester_id: int) -> float:
        """
        Calculate GPA for a student in a session/semester.
        """
        results = self.get_student_results(student_id, session_id, semester_id)
        
        # Filter only published results
        published_results = [r for r in results if r.status == "Published"]
        
        return self.grading_service.calculate_gpa(published_results)
    
    def calculate_student_cgpa(self, student_id: int) -> float:
        """
        Calculate CGPA for a student across all sessions.
        """
        # Get all published results for student
        results = self.session.query(CourseResult).join(CourseRegistration).filter(
            CourseRegistration.student_id == student_id,
            CourseResult.status == "Published"
        ).all()
        
        return self.grading_service.calculate_gpa(results)
    
    def get_result_statistics(self, course_id: int, session_id: int, semester_id: int) -> Dict[str, Any]:
        """
        Get statistics for course results.
        """
        results = self.get_course_results(course_id, session_id, semester_id)
        
        if not results:
            return {
                "total_results": 0,
                "published": 0,
                "draft": 0,
                "average_percentage": 0,
                "average_gpa": 0,
                "pass_rate": 0,
                "fail_rate": 0,
                "grade_distribution": {}
            }
        
        published = [r for r in results if r.status == "Published"]
        
        if not published:
            return {
                "total_results": len(results),
                "published": 0,
                "draft": len(results),
                "average_percentage": 0,
                "average_gpa": 0,
                "pass_rate": 0,
                "fail_rate": 0,
                "grade_distribution": {}
            }
        
        # Calculate statistics
        total_score = sum(r.total_score for r in published if r.total_score is not None)
        average_percentage = total_score / len(published) if published else 0
        
        # Calculate GPA
        total_credits = sum(r.credit_units or 0 for r in published)
        total_points = sum((r.credit_units or 0) * (r.grade_points or 0) for r in published)
        average_gpa = total_points / total_credits if total_credits > 0 else 0
        
        # Pass/Fail rate
        passed = sum(1 for r in published if r.grade_points and r.grade_points > 0)
        failed = sum(1 for r in published if r.grade_points and r.grade_points == 0)
        
        pass_rate = (passed / len(published) * 100) if published else 0
        fail_rate = (failed / len(published) * 100) if published else 0
        
        # Grade distribution
        grade_distribution = {}
        for result in published:
            grade = result.grade_symbol or "N/A"
            grade_distribution[grade] = grade_distribution.get(grade, 0) + 1
        
        return {
            "total_results": len(results),
            "published": len(published),
            "draft": len(results) - len(published),
            "average_percentage": average_percentage,
            "average_gpa": average_gpa,
            "pass_rate": pass_rate,
            "fail_rate": fail_rate,
            "grade_distribution": grade_distribution
        }
