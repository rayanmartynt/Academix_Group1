"""
Grading system service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models.grading_policy import GradingPolicy
from database.models.grade_definition import GradeDefinition
from database.models.course_result import CourseResult
from repositories.base_repository import BaseRepository
from utils.exceptions import ValidationError, NotFoundError, DuplicateError
import logging

logger = logging.getLogger(__name__)


class GradingPolicyRepository(BaseRepository[GradingPolicy]):
    """Repository for GradingPolicy operations."""
    
    def __init__(self, session: Session):
        super().__init__(GradingPolicy, session)
    
    def get_current(self) -> Optional[GradingPolicy]:
        """Get the current grading policy."""
        return self.session.query(GradingPolicy).filter(GradingPolicy.is_current == True).first()
    
    def set_current(self, policy_id: int) -> bool:
        """Set a policy as current (unset others)."""
        self.session.query(GradingPolicy).filter(GradingPolicy.is_current == True).update({"is_current": False})
        policy = self.get_by_id(policy_id)
        if policy:
            policy.is_current = True
            self.session.commit()
            return True
        return False
    
    def name_exists(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Check if policy name exists."""
        query = self.session.query(GradingPolicy).filter(GradingPolicy.name == name)
        if exclude_id:
            query = query.filter(GradingPolicy.policy_id != exclude_id)
        return query.first() is not None


class GradeDefinitionRepository(BaseRepository[GradeDefinition]):
    """Repository for GradeDefinition operations."""
    
    def __init__(self, session: Session):
        super().__init__(GradeDefinition, session)
    
    def get_by_policy(self, policy_id: int) -> List[GradeDefinition]:
        """Get all grade definitions for a policy."""
        return self.session.query(GradeDefinition).filter(
            GradeDefinition.policy_id == policy_id
        ).order_by(GradeDefinition.min_percentage.desc()).all()
    
    def get_grade_for_percentage(self, policy_id: int, percentage: float) -> Optional[GradeDefinition]:
        """Get the grade definition for a given percentage."""
        return self.session.query(GradeDefinition).filter(
            GradeDefinition.policy_id == policy_id,
            GradeDefinition.min_percentage <= percentage,
            GradeDefinition.max_percentage >= percentage
        ).first()
    
    def symbol_exists(self, policy_id: int, symbol: str, exclude_id: Optional[int] = None) -> bool:
        """Check if grade symbol exists in policy."""
        query = self.session.query(GradeDefinition).filter(
            GradeDefinition.policy_id == policy_id,
            GradeDefinition.grade_symbol == symbol
        )
        if exclude_id:
            query = query.filter(GradeDefinition.grade_id != exclude_id)
        return query.first() is not None


class GradingService:
    """
    Service for grading system operations.
    """
    
    # Special statuses that are not grades
    SPECIAL_STATUSES = ["GNS", "DNA", "DNS"]
    
    def __init__(self, session: Session):
        self.session = session
        self.policy_repo = GradingPolicyRepository(session)
        self.grade_repo = GradeDefinitionRepository(session)
    
    # Grading Policy operations
    def create_policy(self, data: Dict[str, Any]) -> GradingPolicy:
        """Create a new grading policy."""
        if not data.get("name"):
            raise ValidationError("Policy name is required")
        
        if self.policy_repo.name_exists(data["name"]):
            raise DuplicateError(f"Policy name '{data['name']}' already exists")
        
        valid = {"name", "institution_id", "is_current", "effective_from"}
        policy = GradingPolicy(**{k: v for k, v in data.items() if k in valid})
        return self.policy_repo.create(policy)
    
    def update_policy(self, policy_id: int, data: Dict[str, Any]) -> GradingPolicy:
        """Update a grading policy."""
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            raise NotFoundError(f"Grading policy with ID {policy_id} not found")
        
        if "name" in data and data["name"] != policy.name:
            if self.policy_repo.name_exists(data["name"], exclude_id=policy_id):
                raise DuplicateError(f"Policy name '{data['name']}' already exists")
        
        for key, value in data.items():
            if hasattr(policy, key):
                setattr(policy, key, value)
        
        return self.policy_repo.update(policy)
    
    def delete_policy(self, policy_id: int) -> bool:
        """Delete a grading policy."""
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            raise NotFoundError(f"Grading policy with ID {policy_id} not found")
        
        if policy.grade_definitions:
            raise ValidationError("Cannot delete policy with existing grade definitions")
        
        return self.policy_repo.delete(policy_id)
    
    def get_policy(self, policy_id: int) -> Optional[GradingPolicy]:
        """Get a grading policy by ID."""
        return self.policy_repo.get_by_id(policy_id)
    
    def get_all_policies(self) -> List[GradingPolicy]:
        """Get all grading policies."""
        return self.policy_repo.get_all()
    
    def get_current_policy(self) -> Optional[GradingPolicy]:
        """Get the current grading policy."""
        return self.policy_repo.get_current()
    
    def set_current_policy(self, policy_id: int) -> bool:
        """Set a policy as current."""
        return self.policy_repo.set_current(policy_id)
    
    # Grade Definition operations
    def create_grade_definition(self, data: Dict[str, Any]) -> GradeDefinition:
        """Create a new grade definition."""
        required_fields = ["policy_id", "grade_symbol", "min_percentage", "max_percentage", "grade_points"]
        for field in required_fields:
            if not data.get(field):
                raise ValidationError(f"{field.replace('_', ' ').title()} is required")
        
        # Validate policy exists
        policy = self.policy_repo.get_by_id(data["policy_id"])
        if not policy:
            raise NotFoundError(f"Grading policy with ID {data['policy_id']} not found")
        
        # Validate percentage range
        if data["min_percentage"] < 0 or data["max_percentage"] > 100:
            raise ValidationError("Percentages must be between 0 and 100")
        if data["min_percentage"] >= data["max_percentage"]:
            raise ValidationError("Min percentage must be less than max percentage")
        
        # Check for overlapping ranges
        existing_grades = self.grade_repo.get_by_policy(data["policy_id"])
        for grade in existing_grades:
            if (data["min_percentage"] < grade.max_percentage and 
                data["max_percentage"] > grade.min_percentage):
                raise ValidationError(f"Grade range overlaps with existing grade '{grade.grade_symbol}'")
        
        # Check for duplicate symbol
        if self.grade_repo.symbol_exists(data["policy_id"], data["grade_symbol"]):
            raise DuplicateError(f"Grade symbol '{data['grade_symbol']}' already exists in this policy")
        
        # Set pass_fail based on grade points
        if "pass_fail" not in data:
            data["pass_fail"] = "Pass" if data["grade_points"] > 0 else "Fail"
        
        valid = {"policy_id", "grade_symbol", "min_percentage", "max_percentage",
                 "grade_points", "pass_fail"}
        grade = GradeDefinition(**{k: v for k, v in data.items() if k in valid})
        return self.grade_repo.create(grade)
    
    def update_grade_definition(self, grade_id: int, data: Dict[str, Any]) -> GradeDefinition:
        """Update a grade definition."""
        grade = self.grade_repo.get_by_id(grade_id)
        if not grade:
            raise NotFoundError(f"Grade definition with ID {grade_id} not found")
        
        # Validate percentage range if provided
        if "min_percentage" in data or "max_percentage" in data:
            min_pct = data.get("min_percentage", grade.min_percentage)
            max_pct = data.get("max_percentage", grade.max_percentage)
            
            if min_pct < 0 or max_pct > 100:
                raise ValidationError("Percentages must be between 0 and 100")
            if min_pct >= max_pct:
                raise ValidationError("Min percentage must be less than max percentage")
            
            # Check for overlapping ranges (excluding self)
            existing_grades = self.grade_repo.get_by_policy(grade.policy_id)
            for existing in existing_grades:
                if existing.grade_id != grade_id:
                    if (min_pct < existing.max_percentage and 
                        max_pct > existing.min_percentage):
                        raise ValidationError(f"Grade range overlaps with existing grade '{existing.grade_symbol}'")
        
        # Check for duplicate symbol if changed
        if "grade_symbol" in data and data["grade_symbol"] != grade.grade_symbol:
            if self.grade_repo.symbol_exists(grade.policy_id, data["grade_symbol"], exclude_id=grade_id):
                raise DuplicateError(f"Grade symbol '{data['grade_symbol']}' already exists in this policy")
        
        # Update pass_fail if grade_points changed
        if "grade_points" in data and "pass_fail" not in data:
            data["pass_fail"] = "Pass" if data["grade_points"] > 0 else "Fail"
        
        for key, value in data.items():
            if hasattr(grade, key):
                setattr(grade, key, value)
        
        return self.grade_repo.update(grade)
    
    def delete_grade_definition(self, grade_id: int) -> bool:
        """Delete a grade definition."""
        grade = self.grade_repo.get_by_id(grade_id)
        if not grade:
            raise NotFoundError(f"Grade definition with ID {grade_id} not found")
        
        return self.grade_repo.delete(grade_id)
    
    def get_grade_definition(self, grade_id: int) -> Optional[GradeDefinition]:
        """Get a grade definition by ID."""
        return self.grade_repo.get_by_id(grade_id)
    
    def get_grade_definitions_by_policy(self, policy_id: int) -> List[GradeDefinition]:
        """Get all grade definitions for a policy."""
        return self.grade_repo.get_by_policy(policy_id)
    
    # Grading operations
    def calculate_grade(self, percentage: float, policy_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Calculate grade for a percentage score.
        """
        if policy_id is None:
            policy = self.get_current_policy()
            if not policy:
                raise ValidationError("No grading policy configured")
            policy_id = policy.policy_id
        
        grade_def = self.grade_repo.get_grade_for_percentage(policy_id, percentage)
        
        if not grade_def:
            raise ValidationError(f"No grade definition found for percentage {percentage}")
        
        return {
            "grade_symbol": grade_def.grade_symbol,
            "grade_points": grade_def.grade_points,
            "grade_description": grade_def.description if hasattr(grade_def, 'description') else grade_def.grade_symbol
        }
    
    def calculate_gpa(self, results: List[CourseResult]) -> float:
        """
        Calculate GPA from course results.
        """
        total_credits = 0
        total_points = 0
        
        for result in results:
            if result.grade_points is not None and result.credit_units:
                total_credits += result.credit_units
                total_points += result.credit_units * result.grade_points
        
        return total_points / total_credits if total_credits > 0 else 0
    
    def calculate_cgpa(self, sessions: List[Dict[str, Any]]) -> float:
        """
        Calculate CGPA from multiple sessions.
        sessions: List of dicts with 'results' and 'session_id'
        """
        total_credits = 0
        total_points = 0
        
        for session_data in sessions:
            results = session_data.get("results", [])
            for result in results:
                if result.grade_points is not None and result.credit_units:
                    total_credits += result.credit_units
                    total_points += result.credit_units * result.grade_points
        
        return total_points / total_credits if total_credits > 0 else 0
    
    def validate_grade_scale(self, policy_id: int) -> Dict[str, Any]:
        """
        Validate that grade scale covers 0-100% without gaps.
        """
        grades = self.grade_repo.get_by_policy(policy_id)
        
        if not grades:
            return {"valid": False, "issues": ["No grade definitions found"]}
        
        issues = []
        
        # Sort by min_percentage
        sorted_grades = sorted(grades, key=lambda g: g.min_percentage)
        
        # Check coverage from 0 to 100
        if sorted_grades[0].min_percentage > 0:
            issues.append(f"Grade scale does not cover 0% (starts at {sorted_grades[0].min_percentage}%)")
        
        if sorted_grades[-1].max_percentage < 100:
            issues.append(f"Grade scale does not cover 100% (ends at {sorted_grades[-1].max_percentage}%)")
        
        # Check for gaps
        for i in range(len(sorted_grades) - 1):
            current = sorted_grades[i]
            next_grade = sorted_grades[i + 1]
            
            if current.max_percentage < next_grade.min_percentage:
                issues.append(f"Gap between {current.grade_symbol} (ends at {current.max_percentage}%) and {next_grade.grade_symbol} (starts at {next_grade.min_percentage}%)")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "grade_count": len(grades)
        }
    
    def get_grade_distribution(self, results: List[CourseResult]) -> Dict[str, int]:
        """
        Get distribution of grades in results.
        """
        distribution = {}
        for result in results:
            grade = result.grade_symbol or "N/A"
            distribution[grade] = distribution.get(grade, 0) + 1
        return distribution
    
    def get_academic_standing(self, cgpa: float) -> str:
        """
        Get academic standing based on CGPA.
        This is configurable - default thresholds provided.
        """
        # Default thresholds (should be configurable in real implementation)
        if cgpa >= 3.5:
            return "Excellent"
        elif cgpa >= 3.0:
            return "Good"
        elif cgpa >= 2.5:
            return "Average"
        elif cgpa >= 2.0:
            return "Pass"
        else:
            return "Fail"
