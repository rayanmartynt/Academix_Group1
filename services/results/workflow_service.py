"""
Result workflow service: submission, review, approval, publication,
corrections, appeals, audit logging, and notifications.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from database.models.course_result import CourseResult
from database.models.result_submission import ResultSubmission
from database.models.result_review import ResultReview
from database.models.result_publication import ResultPublication
from database.models.result_correction import ResultCorrection
from database.models.result_appeal import ResultAppeal
from database.models.audit_log import AuditLog
from database.models.notification import Notification
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.student import Student
from database.models.lecturer import Lecturer
from database.models.user import User
from database.models.lecturer_assignment import LecturerCourseAssignment
from utils.exceptions import ValidationError, NotFoundError, AuthorizationError
import logging

logger = logging.getLogger(__name__)

# Valid workflow transitions
TRANSITIONS = {
    "Draft": ["Submitted"],
    "Submitted": ["Under Review", "Rejected"],
    "Under Review": ["Approved", "Rejected"],
    "Rejected": ["Draft"],  # lecturer may resubmit after rejection
    "Approved": ["Published", "Under Review"],  # can return to review
    "Published": [],  # immutable - corrections only via ResultCorrection
    "Archived": [],
}


class ResultWorkflowService:
    """
    Service enforcing the official result workflow with RBAC and auditability.
    """

    def __init__(self, session: Session):
        self.session = session

    # ---------- helpers ----------
    def _get_result(self, result_id: int) -> CourseResult:
        result = self.session.query(CourseResult).filter(CourseResult.result_id == result_id).first()
        if not result:
            raise NotFoundError(f"Result with ID {result_id} not found")
        return result

    def _get_user_role(self, user_id: int) -> str:
        user = self.session.query(User).filter(User.user_id == user_id).first()
        if not user:
            raise NotFoundError(f"User with ID {user_id} not found")
        return user.role

    def _is_course_lecturer(self, user_id: int, course_id: int, session_id: int, semester_id: int) -> bool:
        """Check if user is the lecturer assigned to this course/session/semester."""
        lecturer = self.session.query(Lecturer).filter(Lecturer.user_id == user_id).first()
        if not lecturer:
            return False
        assignment = self.session.query(LecturerCourseAssignment).filter(
            LecturerCourseAssignment.lecturer_id == lecturer.lecturer_id,
            LecturerCourseAssignment.course_id == course_id,
            LecturerCourseAssignment.session_id == session_id,
            LecturerCourseAssignment.semester_id == semester_id,
        ).first()
        return assignment is not None

    def _log_audit(self, user_id: int, action: str, entity_type: str,
                   entity_id: int, old_value: Any = None, new_value: Any = None,
                   reason: str = None, ip_address: str = None) -> None:
        log = AuditLog(
            user_id=user_id, action=action, entity_type=entity_type,
            entity_id=entity_id, old_value=str(old_value) if old_value is not None else None,
            new_value=str(new_value) if new_value is not None else None,
            reason=reason, ip_address=ip_address,
        )
        self.session.add(log)

    def _notify(self, user_id: int, title: str, message: str,
                notification_type: str = "Info", related_entity_type: str = None,
                related_entity_id: int = None) -> None:
        notif = Notification(
            user_id=user_id, title=title, message=message,
            notification_type=notification_type,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
        )
        self.session.add(notif)

    def _get_result_context(self, result: CourseResult) -> Dict[str, Any]:
        """Get course/session/semester/student context for a result."""
        reg = self.session.query(CourseRegistration).filter(
            CourseRegistration.registration_id == result.registration_id
        ).first()
        course = self.session.query(Course).filter(Course.course_id == reg.course_id).first()
        student = self.session.query(Student).filter(Student.student_id == reg.student_id).first()
        return {"registration": reg, "course": course, "student": student}

    def _check_transition(self, result: CourseResult, target: str) -> None:
        allowed = TRANSITIONS.get(result.status, [])
        if target not in allowed:
            raise ValidationError(
                f"Cannot transition result from '{result.status}' to '{target}'. "
                f"Allowed: {', '.join(allowed) if allowed else 'none (final state)'}"
            )

    # ---------- workflow actions ----------
    def submit_results(self, result_ids: List[int], submitted_by: int) -> Dict[str, Any]:
        """
        Lecturer submits Draft results for review.
        Only the assigned lecturer may submit; cannot submit own-review later.
        """
        role = self._get_user_role(submitted_by)
        if role not in ("Lecturer", "Administrator", "ExaminationOfficer"):
            raise AuthorizationError("Only lecturers or officers may submit results")

        submitted, errors = [], []
        for rid in result_ids:
            try:
                result = self._get_result(rid)
                ctx = self._get_result_context(result)
                reg = ctx["registration"]

                if result.status != "Draft":
                    raise ValidationError(f"Result {rid} is '{result.status}', not Draft")

                if role == "Lecturer" and not self._is_course_lecturer(
                    submitted_by, reg.course_id, reg.session_id, reg.semester_id
                ):
                    raise AuthorizationError("You are not the assigned lecturer for this course")

                old = result.status
                result.status = "Submitted"
                result.updated_at = datetime.utcnow()

                sub = ResultSubmission(
                    result_id=rid, submitted_by=submitted_by,
                    submitted_at=datetime.utcnow(), status="Submitted",
                )
                self.session.add(sub)

                self._log_audit(submitted_by, "SUBMIT_RESULT", "CourseResult", rid, old, "Submitted")
                if ctx["student"] and ctx["student"].user_id:
                    self._notify(
                        ctx["student"].user_id,
                        "Result Submitted",
                        f"Your result for {ctx['course'].course_code if ctx['course'] else 'course'} has been submitted for review.",
                        "Info", "CourseResult", rid,
                    )
                submitted.append(rid)
            except Exception as e:
                errors.append({"result_id": rid, "error": str(e)})

        self.session.commit()
        return {"submitted": submitted, "errors": errors}

    def start_review(self, result_id: int, reviewer_id: int) -> CourseResult:
        """Examination officer/admin begins review of a submitted result."""
        role = self._get_user_role(reviewer_id)
        if role not in ("ExaminationOfficer", "Administrator"):
            raise AuthorizationError("Only examination officers or admins may review results")

        result = self._get_result(result_id)
        ctx = self._get_result_context(result)
        reg = ctx["registration"]

        # Lecturer cannot review own submission
        if role == "Lecturer":
            raise AuthorizationError("Lecturers cannot review results")

        self._check_transition(result, "Under Review")
        old = result.status
        result.status = "Under Review"
        result.updated_at = datetime.utcnow()

        review = ResultReview(
            result_id=result_id, reviewer_id=reviewer_id,
            review_status="Under Review", reviewed_at=datetime.utcnow(),
        )
        self.session.add(review)
        self._log_audit(reviewer_id, "START_REVIEW", "CourseResult", result_id, old, "Under Review")
        self.session.commit()
        return result

    def approve_result(self, result_id: int, reviewer_id: int,
                       comments: str = None) -> CourseResult:
        """Approve a result under review. Lecturer cannot approve own results."""
        role = self._get_user_role(reviewer_id)
        if role not in ("ExaminationOfficer", "Administrator"):
            raise AuthorizationError("Only examination officers or admins may approve results")

        result = self._get_result(result_id)
        ctx = self._get_result_context(result)
        reg = ctx["registration"]

        # Self-approval check: if the reviewer is the lecturer who submitted
        latest_sub = self.session.query(ResultSubmission).filter(
            ResultSubmission.result_id == result_id
        ).order_by(ResultSubmission.submission_id.desc()).first()
        if latest_sub:
            submitter_lecturer = self.session.query(Lecturer).filter(
                Lecturer.user_id == latest_sub.submitted_by
            ).first()
            reviewer_lecturer = self.session.query(Lecturer).filter(
                Lecturer.user_id == reviewer_id
            ).first()
            if submitter_lecturer and reviewer_lecturer and \
               submitter_lecturer.lecturer_id == reviewer_lecturer.lecturer_id:
                raise AuthorizationError("You cannot approve a result you submitted")

        self._check_transition(result, "Approved")
        old = result.status
        result.status = "Approved"
        result.updated_at = datetime.utcnow()

        review = self.session.query(ResultReview).filter(
            ResultReview.result_id == result_id,
            ResultReview.review_status == "Under Review",
        ).order_by(ResultReview.review_id.desc()).first()
        if review:
            review.review_status = "Approved"
            review.comments = comments
            review.reviewed_at = datetime.utcnow()

        self._log_audit(reviewer_id, "APPROVE_RESULT", "CourseResult", result_id, old, "Approved", comments)
        if ctx["student"] and ctx["student"].user_id:
            self._notify(
                ctx["student"].user_id, "Result Approved",
                f"Your result for {ctx['course'].course_code if ctx['course'] else 'course'} has been approved.",
                "Success", "CourseResult", result_id,
            )
        self.session.commit()
        return result

    def reject_result(self, result_id: int, reviewer_id: int,
                      comments: str = None) -> CourseResult:
        """Reject a result under review or submitted."""
        role = self._get_user_role(reviewer_id)
        if role not in ("ExaminationOfficer", "Administrator"):
            raise AuthorizationError("Only examination officers or admins may reject results")

        result = self._get_result(result_id)
        self._check_transition(result, "Rejected")
        old = result.status
        result.status = "Rejected"
        result.updated_at = datetime.utcnow()

        review = self.session.query(ResultReview).filter(
            ResultReview.result_id == result_id
        ).order_by(ResultReview.review_id.desc()).first()
        if review:
            review.review_status = "Rejected"
            review.comments = comments
            review.reviewed_at = datetime.utcnow()

        self._log_audit(reviewer_id, "REJECT_RESULT", "CourseResult", result_id, old, "Rejected", comments)
        self.session.commit()
        return result

    def publish_result(self, result_id: int, publisher_id: int) -> CourseResult:
        """Publish an approved result. Only Approved results may be published."""
        role = self._get_user_role(publisher_id)
        if role not in ("ExaminationOfficer", "Administrator"):
            raise AuthorizationError("Only examination officers or admins may publish results")

        result = self._get_result(result_id)
        ctx = self._get_result_context(result)

        if result.status != "Approved":
            raise ValidationError(
                f"Result must be 'Approved' before publication (current: '{result.status}')"
            )

        old = result.status
        result.status = "Published"
        result.updated_at = datetime.utcnow()

        pub = ResultPublication(
            result_id=result_id, published_by=publisher_id,
            published_at=datetime.utcnow(),
        )
        self.session.add(pub)

        self._log_audit(publisher_id, "PUBLISH_RESULT", "CourseResult", result_id, old, "Published")
        if ctx["student"] and ctx["student"].user_id:
            self._notify(
                ctx["student"].user_id, "Result Published",
                f"Your result for {ctx['course'].course_code if ctx['course'] else 'course'} has been published.",
                "Success", "CourseResult", result_id,
            )
        self.session.commit()
        return result

    def publish_results_batch(self, result_ids: List[int], publisher_id: int) -> Dict[str, Any]:
        """Publish multiple approved results."""
        published, errors = [], []
        for rid in result_ids:
            try:
                self.publish_result(rid, publisher_id)
                published.append(rid)
            except Exception as e:
                errors.append({"result_id": rid, "error": str(e)})
        return {"published": published, "errors": errors}

    # ---------- corrections (published results) ----------
    def request_correction(self, result_id: int, requested_by: int,
                           field_name: str, old_value: Any, new_value: Any,
                           reason: str) -> ResultCorrection:
        """Request a correction on a published result. Creates audit record."""
        role = self._get_user_role(requested_by)
        if role not in ("ExaminationOfficer", "Administrator", "Lecturer"):
            raise AuthorizationError("Insufficient permissions for corrections")

        result = self._get_result(result_id)
        if result.status != "Published":
            raise ValidationError("Corrections only apply to Published results")

        if role == "Lecturer":
            ctx = self._get_result_context(result)
            reg = ctx["registration"]
            if not self._is_course_lecturer(
                requested_by, reg.course_id, reg.session_id, reg.semester_id
            ):
                raise AuthorizationError("You are not the assigned lecturer for this course")

        correction = ResultCorrection(
            result_id=result_id, requested_by=requested_by,
            field_name=field_name, old_value=str(old_value),
            new_value=str(new_value), reason=reason,
            status="Pending", requested_at=datetime.utcnow(),
        )
        self.session.add(correction)
        self._log_audit(requested_by, "REQUEST_CORRECTION", "CourseResult", result_id,
                        old_value, new_value, reason)
        self.session.commit()
        return correction

    def approve_correction(self, correction_id: int, approver_id: int) -> ResultCorrection:
        """Approve and apply a correction to a published result."""
        role = self._get_user_role(approver_id)
        if role not in ("ExaminationOfficer", "Administrator"):
            raise AuthorizationError("Only officers/admins may approve corrections")

        correction = self.session.query(ResultCorrection).filter(
            ResultCorrection.correction_id == correction_id
        ).first()
        if not correction:
            raise NotFoundError("Correction not found")
        if correction.status != "Pending":
            raise ValidationError(f"Correction is '{correction.status}', not Pending")

        result = self._get_result(correction.result_id)
        if result.status != "Published":
            raise ValidationError("Result is no longer published")

        # Allow the DB trigger to permit this controlled correction
        self.session.execute(text("SET LOCAL app.allow_correction = 'on'"))

        # Apply the correction
        if hasattr(result, correction.field_name):
            setattr(result, correction.field_name, correction.new_value)
            result.updated_at = datetime.utcnow()

        correction.status = "Approved"
        correction.approved_by = approver_id
        correction.approved_at = datetime.utcnow()

        # Record the change in academic history
        self._log_audit(approver_id, "APPLY_CORRECTION", "CourseResult",
                        result.result_id, correction.old_value, correction.new_value,
                        correction.reason)
        self.session.commit()
        return correction

    # ---------- appeals ----------
    def submit_appeal(self, result_id: int, student_user_id: int,
                      reason: str) -> ResultAppeal:
        """Student submits an appeal against a published result."""
        result = self._get_result(result_id)
        ctx = self._get_result_context(result)
        if not ctx["student"] or ctx["student"].user_id != student_user_id:
            raise AuthorizationError("You can only appeal your own results")
        if result.status != "Published":
            raise ValidationError("Appeals only apply to Published results")

        # Check for existing open appeal
        existing = self.session.query(ResultAppeal).filter(
            ResultAppeal.result_id == result_id,
            ResultAppeal.student_id == ctx["student"].student_id,
            ResultAppeal.status.in_(["Submitted", "Under Review", "Awaiting Lecturer"]),
        ).first()
        if existing:
            raise ValidationError("An open appeal already exists for this result")

        reg = ctx["registration"]
        appeal = ResultAppeal(
            result_id=result_id, student_id=ctx["student"].student_id,
            course_id=reg.course_id, registration_id=reg.registration_id,
            session_id=result.session_id, semester_id=result.semester_id,
            category="General", description=reason,
            status="Submitted", submitted_at=datetime.utcnow(),
        )
        self.session.add(appeal)
        self._log_audit(student_user_id, "SUBMIT_APPEAL", "CourseResult", result_id, None, reason)
        self.session.commit()
        return appeal

    def resolve_appeal(self, appeal_id: int, resolver_id: int,
                       resolution: str, status: str = "Resolved") -> ResultAppeal:
        """Resolve an appeal (officer/admin only)."""
        role = self._get_user_role(resolver_id)
        if role not in ("ExaminationOfficer", "Administrator"):
            raise AuthorizationError("Only officers/admins may resolve appeals")

        appeal = self.session.query(ResultAppeal).filter(
            ResultAppeal.appeal_id == appeal_id
        ).first()
        if not appeal:
            raise NotFoundError("Appeal not found")

        appeal.status = status
        appeal.resolution = resolution
        appeal.resolved_by = resolver_id
        appeal.resolved_at = datetime.utcnow()

        self._log_audit(resolver_id, "RESOLVE_APPEAL", "ResultAppeal", appeal_id,
                        appeal.status, status, resolution)
        self.session.commit()
        return appeal

    # ---------- queries ----------
    def get_pending_submissions(self, user_id: int) -> List[CourseResult]:
        """Get results awaiting review (for officers)."""
        return self.session.query(CourseResult).filter(
            CourseResult.status.in_(["Submitted", "Under Review"])
        ).all()

    def get_results_by_status(self, status: str) -> List[CourseResult]:
        return self.session.query(CourseResult).filter(CourseResult.status == status).all()

    def get_result_history(self, result_id: int) -> List[AuditLog]:
        """Get audit trail for a result."""
        return self.session.query(AuditLog).filter(
            AuditLog.entity_type == "CourseResult",
            AuditLog.entity_id == result_id,
        ).order_by(AuditLog.timestamp.desc()).all()

    def get_student_results(self, student_user_id: int,
                            published_only: bool = True) -> List[CourseResult]:
        """Get results visible to a student (own records, published only by default)."""
        student = self.session.query(Student).filter(Student.user_id == student_user_id).first()
        if not student:
            return []
        query = self.session.query(CourseResult).join(
            CourseRegistration,
            CourseResult.registration_id == CourseRegistration.registration_id,
        ).filter(CourseRegistration.student_id == student.student_id)
        if published_only:
            query = query.filter(CourseResult.status == "Published")
        return query.all()

    def get_lecturer_results(self, lecturer_user_id: int) -> List[CourseResult]:
        """Get results for courses assigned to a lecturer."""
        lecturer = self.session.query(Lecturer).filter(Lecturer.user_id == lecturer_user_id).first()
        if not lecturer:
            return []
        course_ids = [a.course_id for a in lecturer.course_assignments]
        if not course_ids:
            return []
        return self.session.query(CourseResult).join(
            CourseRegistration,
            CourseResult.registration_id == CourseRegistration.registration_id,
        ).filter(CourseRegistration.course_id.in_(course_ids)).all()
