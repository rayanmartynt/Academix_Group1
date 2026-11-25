"""
Repository classes for database operations.
"""
from repositories.base_repository import BaseRepository
from repositories.user_repository import UserRepository
from repositories.student_repository import StudentRepository
from repositories.lecturer_repository import LecturerRepository
from repositories.course_repository import CourseRepository
from repositories.assessment_repository import AssessmentRepository
from repositories.result_repository import ResultRepository
from repositories.appeal_repository import AppealRepository
from repositories.audit_repository import AuditRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "StudentRepository",
    "LecturerRepository",
    "CourseRepository",
    "AssessmentRepository",
    "ResultRepository",
    "AppealRepository",
    "AuditRepository",
]
