"""Student academic history - all published results across sessions."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from ui.shared.styles.theme import Theme
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.results.workflow_service import ResultWorkflowService
from database.models.course_result import CourseResult
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class StudentHistoryWidget(QWidget):
    """Full academic history: every published result grouped by term."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("Academic History")
        title.setProperty("title", True)
        layout.addWidget(title)

        self.summary = QLabel("")
        self.summary.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(self.summary)

        self.table = DataTable()
        self.table.set_columns([
            "Session", "Semester", "Course", "Score", "Grade", "Points", "Credits"
        ])
        layout.addWidget(self.table)
        self.load()

    def load(self):
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                results = service.get_student_results(self.user_id, published_only=True)

                data = []
                total_cr = total_pts = 0
                for r in results:
                    reg = session.query(CourseRegistration).filter(
                        CourseRegistration.registration_id == r.registration_id).first()
                    course = session.query(Course).filter(Course.course_id == reg.course_id).first() if reg else None
                    sess = session.query(AcademicSession).filter(
                        AcademicSession.session_id == r.session_id).first()
                    sem = session.query(Semester).filter(
                        Semester.semester_id == r.semester_id).first()
                    cr = r.credit_units or (course.credit_units if course else 0)
                    total_cr += cr
                    total_pts += cr * (r.grade_points or 0)
                    data.append({
                        "Session": sess.name if sess else "-",
                        "Semester": sem.name if sem else "-",
                        "Course": course.course_code if course else "-",
                        "Score": f"{r.total_score:.1f}" if r.total_score is not None else "-",
                        "Grade": r.grade_symbol or "-",
                        "Points": r.grade_points if r.grade_points is not None else "-",
                        "Credits": cr,
                    })
                self.table.set_data(data)
                cgpa = total_pts / total_cr if total_cr else 0
                self.summary.setText(
                    f"{len(results)} published result(s) | {total_cr} credits | CGPA {cgpa:.2f}")
        except Exception as e:
            logger.error(f"Error loading history: {e}")
            notify_error(self, "Error", str(e))
