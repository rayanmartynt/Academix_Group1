"""Student-facing results view - published results only."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QDialog
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import SecondaryButton
from ui.shared.components.dialogs import FormDialog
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


class StudentResultsWidget(QWidget):
    """Shows a student's published results with GPA summary."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("My Results")
        title.setProperty("title", True)
        layout.addWidget(title)

        self.summary = QLabel("")
        layout.addWidget(self.summary)

        self.table = DataTable()
        self.table.set_columns([
            "Course", "Session", "Semester", "Score", "Grade", "Points", "Credits"
        ])
        layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        appeal_btn = SecondaryButton("File Appeal")
        appeal_btn.clicked.connect(self.file_appeal)
        btn_row.addWidget(appeal_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.results = []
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
                    course = session.query(Course).filter(Course.course_id == reg.course_id).first()
                    sess = session.query(AcademicSession).filter(
                        AcademicSession.session_id == r.session_id).first()
                    sem = session.query(Semester).filter(
                        Semester.semester_id == r.semester_id).first()
                    cr = r.credit_units or (course.credit_units if course else 0)
                    total_cr += cr
                    total_pts += cr * (r.grade_points or 0)
                    data.append({
                        "Course": f"{course.course_code} - {course.title}" if course else "N/A",
                        "Session": sess.name if sess else "-",
                        "Semester": sem.name if sem else "-",
                        "Score": f"{r.total_score:.1f}" if r.total_score is not None else "-",
                        "Grade": r.grade_symbol or "-",
                        "Points": r.grade_points if r.grade_points is not None else "-",
                        "Credits": cr,
                    })
                self.results = results
                self.table.set_data(data)
                cgpa = total_pts / total_cr if total_cr else 0
                self.summary.setText(
                    f"Published results: {len(results)} | Credits: {total_cr} | CGPA: {cgpa:.2f}"
                )
        except Exception as e:
            logger.error(f"Error loading student results: {e}")
            notify_error(self, "Error", str(e))

    def file_appeal(self):
        """File an appeal against the selected published result."""
        row = self.table.currentRow()
        if row < 0 or row >= len(self.results):
            notify_warning(self, "Warning", "Select a result first")
            return
        result = self.results[row]
        dialog = FormDialog("File Appeal", {
            "category": "Appeal Category (e.g., Grading Error, Score Dispute)",
            "description": "Describe your appeal",
        }, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.result_data
        if not d.get("description"):
            notify_warning(self, "Warning", "Please describe your appeal")
            return
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                service.submit_appeal(result.result_id, self.user_id, d["description"])
            notify_info(self, "Success", "Appeal submitted for review")
        except Exception as e:
            notify_error(self, "Error", str(e))
