"""
Database models for Academix.
"""
from database.models.user import User
from database.models.student import Student
from database.models.lecturer import Lecturer
from database.models.examination_officer import ExaminationOfficer
from database.models.institution import Institution
from database.models.faculty import Faculty
from database.models.department import Department
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.course import Course
from database.models.course_prerequisite import CoursePrerequisite
from database.models.lecturer_assignment import LecturerCourseAssignment
from database.models.course_registration import CourseRegistration
from database.models.assessment import Assessment
from database.models.assessment_score import AssessmentScore
from database.models.grading_policy import GradingPolicy
from database.models.grade_definition import GradeDefinition
from database.models.course_result import CourseResult
from database.models.result_submission import ResultSubmission
from database.models.result_review import ResultReview
from database.models.result_publication import ResultPublication
from database.models.result_correction import ResultCorrection
from database.models.academic_history import AcademicHistory
from database.models.transcript import Transcript
from database.models.result_appeal import ResultAppeal
from database.models.notification import Notification
from database.models.audit_log import AuditLog
from database.models.system_setting import SystemSetting
from database.models.backup_record import BackupRecord

__all__ = [
    "User",
    "Student",
    "Lecturer",
    "ExaminationOfficer",
    "Institution",
    "Faculty",
    "Department",
    "Programme",
    "AcademicLevel",
    "AcademicSession",
    "Semester",
    "Course",
    "CoursePrerequisite",
    "LecturerCourseAssignment",
    "CourseRegistration",
    "Assessment",
    "AssessmentScore",
    "GradingPolicy",
    "GradeDefinition",
    "CourseResult",
    "ResultSubmission",
    "ResultReview",
    "ResultPublication",
    "ResultCorrection",
    "AcademicHistory",
    "Transcript",
    "ResultAppeal",
    "Notification",
    "AuditLog",
    "SystemSetting",
    "BackupRecord",
]
