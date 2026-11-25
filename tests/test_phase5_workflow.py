"""Test Phase 5 result workflow."""
import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.database import get_session, engine, Base
import database.models
from services.results.workflow_service import ResultWorkflowService
from database.models.course_result import CourseResult
from database.models.user import User
from database.models.result_submission import ResultSubmission
from database.models.result_publication import ResultPublication
from database.models.audit_log import AuditLog
from database.models.notification import Notification

Base.metadata.create_all(bind=engine)

with get_session() as session:
    # Find an existing draft result or create one via engine
    result = session.query(CourseResult).first()
    if not result:
        # Use calculation engine on existing registration
        from services.results.calculation_engine import ResultCalculationEngine
        from database.models.course_registration import CourseRegistration
        reg = session.query(CourseRegistration).first()
        if reg:
            engine_svc = ResultCalculationEngine(session)
            data = engine_svc.calculate_course_result(reg.registration_id)
            result = engine_svc.save_course_result(data)
            print(f"Created draft result {result.result_id}")
        else:
            print("No registration found - run Phase 3/4 tests first")
            sys.exit(1)
    else:
        print(f"Using result {result.result_id} (status={result.status})")

    service = ResultWorkflowService(session)
    officer = session.query(User).filter(User.role == "ExaminationOfficer").first()
    admin = session.query(User).filter(User.role == "Administrator").first()
    lecturer = session.query(User).filter(User.role == "Lecturer").first()
    student = session.query(User).filter(User.role == "Student").first()
    actor = officer or admin or lecturer

    rid = result.result_id
    print(f"\n--- Workflow test on result {rid} (actor={actor.username}, role={actor.role}) ---")

    # Reset to Draft if needed for clean test
    if result.status != "Draft":
        result.status = "Draft"
        session.commit()
        print("Reset result to Draft")

    # 1. Submit (as lecturer if assigned, else officer)
    submitter = lecturer if lecturer else actor
    try:
        out = service.submit_results([rid], submitter.user_id)
        print(f"1. Submit: {out}")
    except Exception as e:
        print(f"1. Submit failed: {e}")

    # 2. Start review
    try:
        service.start_review(rid, actor.user_id)
        print("2. Start review: OK -> Under Review")
    except Exception as e:
        print(f"2. Start review failed: {e}")

    # 3. Approve
    try:
        service.approve_result(rid, actor.user_id, "Looks good")
        print("3. Approve: OK -> Approved")
    except Exception as e:
        print(f"3. Approve failed: {e}")

    # 4. Publish
    try:
        service.publish_result(rid, actor.user_id)
        print("4. Publish: OK -> Published")
    except Exception as e:
        print(f"4. Publish failed: {e}")

    # 5. Verify immutability - direct status change blocked by workflow
    try:
        service.start_review(rid, actor.user_id)
        print("5. FAIL: transition from Published was allowed")
    except Exception as e:
        print(f"5. Published immutability enforced: {e}")

    # 6. Student can see published result
    if student:
        student_results = service.get_student_results(student.user_id)
        print(f"6. Student sees {len(student_results)} published result(s)")

    # 7. Audit log entries exist
    logs = service.get_result_history(rid)
    print(f"7. Audit entries: {len(logs)}")
    for l in logs[:5]:
        print(f"   {l.action}: {l.old_value} -> {l.new_value}")

    # 8. Notifications created
    notifs = session.query(Notification).count()
    print(f"8. Total notifications in DB: {notifs}")

print("\nPhase 5 workflow test complete")
