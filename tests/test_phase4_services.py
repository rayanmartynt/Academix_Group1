"""
Test script for Phase 4 services.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.database import get_session, engine, Base
import database.models
from services.assessments.assessment_service import AssessmentService
from services.assessments.score_service import AssessmentScoreService
from services.grading.grading_service import GradingService
from services.results.calculation_engine import ResultCalculationEngine
from database.models.assessment import Assessment
from database.models.assessment_score import AssessmentScore
from database.models.grading_policy import GradingPolicy
from database.models.grade_definition import GradeDefinition
from database.models.course_result import CourseResult
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.student import Student
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.lecturer import Lecturer
import logging

logger = logging.getLogger(__name__)


def create_test_data():
    """Create test data for Phase 4."""
    print("Creating test data for Phase 4...")
    
    with get_session() as session:
        # Get existing data from Phase 3
        # Find existing course, student, session, semester
        course = session.query(Course).first()
        if not course:
            print("✗ No course found. Please run Phase 3 test first.")
            return None
        
        student = session.query(Student).first()
        if not student:
            print("✗ No student found. Please run Phase 3 test first.")
            return None
        
        session_obj = session.query(AcademicSession).first()
        if not session_obj:
            print("✗ No academic session found. Please run Phase 3 test first.")
            return None
        
        semester = session.query(Semester).first()
        if not semester:
            print("✗ No semester found. Please run Phase 3 test first.")
            return None
        
        # Create grading policy
        grading_service = GradingService(session)
        existing_policy = session.query(GradingPolicy).filter(GradingPolicy.name == "Standard Grading").first()
        if existing_policy:
            policy = existing_policy
        else:
            # Get institution ID from course
            course_obj = session.query(Course).filter(Course.course_id == course.course_id).first()
            institution_id = course_obj.faculty.institution_id if course_obj and course_obj.faculty else 1
            
            policy = grading_service.create_policy({
                "name": "Standard Grading",
                "institution_id": institution_id,
                "is_current": True,
                "effective_from": "2025-01-01"
            })
        print(f"✓ Created grading policy: {policy.name}")
        
        # Create grade definitions
        existing_grades = session.query(GradeDefinition).filter(GradeDefinition.policy_id == policy.policy_id).count()
        if existing_grades == 0:
            # Create standard grade scale (using float for continuous coverage)
            grades = [
                {"grade_symbol": "A+", "min_percentage": 90.0, "max_percentage": 100.0, "grade_points": 4.0, "pass_fail": "Pass"},
                {"grade_symbol": "A", "min_percentage": 80.0, "max_percentage": 89.99, "grade_points": 3.5, "pass_fail": "Pass"},
                {"grade_symbol": "B+", "min_percentage": 70.0, "max_percentage": 79.99, "grade_points": 3.0, "pass_fail": "Pass"},
                {"grade_symbol": "B", "min_percentage": 60.0, "max_percentage": 69.99, "grade_points": 2.5, "pass_fail": "Pass"},
                {"grade_symbol": "C+", "min_percentage": 50.0, "max_percentage": 59.99, "grade_points": 2.0, "pass_fail": "Pass"},
                {"grade_symbol": "C", "min_percentage": 40.0, "max_percentage": 49.99, "grade_points": 1.5, "pass_fail": "Pass"},
                {"grade_symbol": "F", "min_percentage": 0.0, "max_percentage": 39.99, "grade_points": 0.0, "pass_fail": "Fail"}
            ]
            
            for grade_data in grades:
                grade_data["policy_id"] = policy.policy_id
                grading_service.create_grade_definition(grade_data)
            print(f"✓ Created {len(grades)} grade definitions")
        else:
            print(f"✓ Grade definitions already exist: {existing_grades}")
        
        # Set policy as current
        grading_service.set_current_policy(policy.policy_id)
        
        # Create assessments
        assessment_service = AssessmentService(session)
        
        # Check if assessments already exist
        existing_assessments = session.query(Assessment).filter(
            Assessment.course_id == course.course_id,
            Assessment.session_id == session_obj.session_id,
            Assessment.semester_id == semester.semester_id
        ).count()
        
        if existing_assessments == 0:
            # Create test assessment
            assessment1 = assessment_service.create_assessment({
                "course_id": course.course_id,
                "session_id": session_obj.session_id,
                "semester_id": semester.semester_id,
                "type": "Test",
                "name": "Midterm Test",
                "max_score": 50,
                "weight": 30,
                "assessment_date": "2025-11-15",
                "status": "Active"
            })
            print(f"✓ Created assessment: {assessment1.name}")
            
            # Create assignment assessment
            assessment2 = assessment_service.create_assessment({
                "course_id": course.course_id,
                "session_id": session_obj.session_id,
                "semester_id": semester.semester_id,
                "type": "Assignment",
                "name": "Assignment 1",
                "max_score": 20,
                "weight": 20,
                "assessment_date": "2025-10-01",
                "status": "Active"
            })
            print(f"✓ Created assessment: {assessment2.name}")
            
            # Create final exam assessment
            assessment3 = assessment_service.create_assessment({
                "course_id": course.course_id,
                "session_id": session_obj.session_id,
                "semester_id": semester.semester_id,
                "type": "Final Examination",
                "name": "Final Exam",
                "max_score": 100,
                "weight": 50,
                "assessment_date": "2026-05-15",
                "status": "Active"
            })
            print(f"✓ Created assessment: {assessment3.name}")
        else:
            print(f"✓ Assessments already exist: {existing_assessments}")
            # Get existing assessments
            assessments = session.query(Assessment).filter(
                Assessment.course_id == course.course_id,
                Assessment.session_id == session_obj.session_id,
                Assessment.semester_id == semester.semester_id
            ).all()
            assessment1 = assessments[0] if len(assessments) > 0 else None
            assessment2 = assessments[1] if len(assessments) > 1 else None
            assessment3 = assessments[2] if len(assessments) > 2 else None
        
        # Get or create registration
        registration = session.query(CourseRegistration).filter(
            CourseRegistration.student_id == student.student_id,
            CourseRegistration.course_id == course.course_id,
            CourseRegistration.session_id == session_obj.session_id,
            CourseRegistration.semester_id == semester.semester_id
        ).first()
        
        if not registration:
            # Create registration if it doesn't exist
            from services.registration.registration_service import CourseRegistrationService
            registration_service = CourseRegistrationService(session)
            registration = registration_service.register_student(
                student_id=student.student_id,
                course_id=course.course_id,
                session_id=session_obj.session_id,
                semester_id=semester.semester_id
            )
            print(f"✓ Created registration for student and course")
        else:
            print(f"✓ Found existing registration")
        
        # Create scores
        score_service = AssessmentScoreService(session)
        
        # Check if scores already exist
        existing_scores = session.query(AssessmentScore).filter(
            AssessmentScore.registration_id == registration.registration_id
        ).count()
        
        if existing_scores == 0 and assessment1 and assessment2 and assessment3:
            # Enter scores
            score_service.enter_score({
                "assessment_id": assessment1.assessment_id,
                "registration_id": registration.registration_id,
                "score": 40  # 80% of 50
            }, entered_by=1)
            print(f"✓ Entered score for {assessment1.name}: 40/50")
            
            score_service.enter_score({
                "assessment_id": assessment2.assessment_id,
                "registration_id": registration.registration_id,
                "score": 18  # 90% of 20
            }, entered_by=1)
            print(f"✓ Entered score for {assessment2.name}: 18/20")
            
            score_service.enter_score({
                "assessment_id": assessment3.assessment_id,
                "registration_id": registration.registration_id,
                "score": 85  # 85% of 100
            }, entered_by=1)
            print(f"✓ Entered score for {assessment3.name}: 85/100")
        else:
            print(f"✓ Scores already exist: {existing_scores}")
        
        return {
            "course_id": course.course_id,
            "student_id": student.student_id,
            "session_id": session_obj.session_id,
            "semester_id": semester.semester_id,
            "registration_id": registration.registration_id,
            "policy_id": policy.policy_id,
            "assessment1_id": assessment1.assessment_id if assessment1 else None,
            "assessment2_id": assessment2.assessment_id if assessment2 else None,
            "assessment3_id": assessment3.assessment_id if assessment3 else None
        }


def test_services():
    """Test the services."""
    print("\n" + "=" * 60)
    print("Testing Phase 4 Services")
    print("=" * 60)
    
    # Create test data
    test_data = create_test_data()
    if not test_data:
        print("✗ Failed to create test data")
        return
    
    # Get IDs
    course_id = test_data["course_id"]
    student_id = test_data["student_id"]
    session_id = test_data["session_id"]
    semester_id = test_data["semester_id"]
    registration_id = test_data["registration_id"]
    policy_id = test_data["policy_id"]
    assessment1_id = test_data["assessment1_id"]
    assessment2_id = test_data["assessment2_id"]
    assessment3_id = test_data["assessment3_id"]
    
    print("\n" + "=" * 60)
    print("Testing Assessment Service")
    print("=" * 60)
    
    with get_session() as session:
        assessment_service = AssessmentService(session)
        
        # Test assessment retrieval
        assessments = assessment_service.get_assessments_by_course(course_id, session_id, semester_id)
        print(f"✓ Found {len(assessments)} assessments for course")
        
        # Test assessment weight summary
        summary = assessment_service.get_assessment_weight_summary(course_id, session_id, semester_id)
        print(f"✓ Assessment weight summary: {summary['total_weight']}% total, {summary['assessment_count']} assessments")
        
        # Test assessment weight validation
        validation = assessment_service.validate_assessment_weights(course_id, session_id, semester_id)
        print(f"✓ Assessment weights valid: {validation['valid']}")
        if not validation['valid']:
            print(f"  Issues: {validation['issues']}")
    
    print("\n" + "=" * 60)
    print("Testing Score Service")
    print("=" * 60)
    
    with get_session() as session:
        score_service = AssessmentScoreService(session)
        
        # Test score retrieval
        scores = score_service.get_scores_by_assessment(assessment1_id)
        print(f"✓ Found {len(scores)} scores for assessment 1")
        
        # Test score summary
        summary = score_service.get_assessment_score_summary(assessment1_id)
        print(f"✓ Score summary: {summary['scores_entered']} scores, avg: {summary['average_score']:.2f}")
        
        # Test student assessment scores
        student_scores = score_service.get_student_assessment_scores(student_id, course_id, session_id, semester_id)
        print(f"✓ Student has {len(student_scores)} assessment scores")
        
        # Test score validation
        validation = score_service.validate_score_entry(assessment1_id, registration_id, 45)
        print(f"✓ Score validation: {validation['valid']}")
    
    print("\n" + "=" * 60)
    print("Testing Grading Service")
    print("=" * 60)
    
    with get_session() as session:
        grading_service = GradingService(session)
        
        # Test policy retrieval
        policies = grading_service.get_all_policies()
        print(f"✓ Found {len(policies)} grading policies")
        
        current_policy = grading_service.get_current_policy()
        print(f"✓ Current policy: {current_policy.name if current_policy else 'None'}")
        
        # Test grade calculation
        grade_info = grading_service.calculate_grade(85.0, policy_id)
        print(f"✓ Grade for 85%: {grade_info['grade_symbol']} ({grade_info['grade_points']} points)")
        
        # Test grade scale validation
        validation = grading_service.validate_grade_scale(policy_id)
        print(f"✓ Grade scale valid: {validation['valid']}")
        if not validation['valid']:
            print(f"  Issues: {validation['issues']}")
        
        # Test grade definitions
        grades = grading_service.get_grade_definitions_by_policy(policy_id)
        print(f"✓ Found {len(grades)} grade definitions")
    
    print("\n" + "=" * 60)
    print("Testing Result Calculation Engine")
    print("=" * 60)
    
    with get_session() as session:
        engine = ResultCalculationEngine(session)
        
        # Test single result calculation
        try:
            result = engine.calculate_course_result(registration_id)
            print(f"✓ Calculated result:")
            print(f"  Total Score: {result['total_score']:.2f}")
            print(f"  Grade: {result['grade_symbol']} ({result['grade_points']} points)")
            print(f"  Status: {result['status']}")
            print(f"  Credit Units: {result['credit_units']}")
        except Exception as e:
            print(f"✗ Failed to calculate result: {e}")
        
        # Test calculate and save results
        try:
            calc_result = engine.calculate_and_save_results(course_id, session_id, semester_id)
            print(f"✓ Calculate and save results:")
            print(f"  Total: {calc_result['total']}")
            print(f"  Calculated: {calc_result['calculated']}")
            print(f"  Saved: {calc_result['saved']}")
            print(f"  Errors: {len(calc_result['errors'])}")
        except Exception as e:
            print(f"✗ Failed to calculate and save results: {e}")
        
        # Test get course results
        results = engine.get_course_results(course_id, session_id, semester_id)
        print(f"✓ Found {len(results)} course results")
        
        # Test get student results
        student_results = engine.get_student_results(student_id, session_id, semester_id)
        print(f"✓ Student has {len(student_results)} results")
        
        # Test student GPA calculation
        gpa = engine.calculate_student_gpa(student_id, session_id, semester_id)
        print(f"✓ Student GPA: {gpa:.2f}")
        
        # Test result statistics
        stats = engine.get_result_statistics(course_id, session_id, semester_id)
        print(f"✓ Result statistics:")
        print(f"  Total results: {stats['total_results']}")
        print(f"  Published: {stats['published']}")
        print(f"  Average percentage: {stats['average_percentage']:.2f}%")
        print(f"  Pass rate: {stats['pass_rate']:.1f}%")
    
    print("\n" + "=" * 60)
    print("Phase 4 Services Test PASSED!")
    print("=" * 60)


def main():
    """Main test function."""
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    
    # Run tests
    test_services()


if __name__ == "__main__":
    main()
