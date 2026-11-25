"""Student's registered courses view."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from ui.shared.styles.theme import Theme
from ui.shared.components.tables import DataTable
from config.database import get_session
from database.models.student import Student
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class StudentCoursesWidget(QWidget):
    """Shows courses the student is registered for."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("My Registered Courses")
        title.setProperty("title", True)
        layout.addWidget(title)

        self.summary = QLabel("")
        self.summary.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(self.summary)

        self.table = DataTable()
        self.table.set_columns(["Course", "Title", "Credits", "Session", "Semester", "Status"])
        layout.addWidget(self.table)
        self.load()

    def load(self):
        try:
            with get_session() as session:
                student = session.query(Student).filter(Student.user_id == self.user_id).first()
                if not student:
                    self.table.set_data([])
                    return
                regs = session.query(CourseRegistration).filter(
                    CourseRegistration.student_id == student.student_id).all()

                data = []
                total_cr = 0
                for r in regs:
                    course = session.query(Course).filter(Course.course_id == r.course_id).first()
                    sess = session.query(AcademicSession).filter(
                        AcademicSession.session_id == r.session_id).first()
                    sem = session.query(Semester).filter(
                        Semester.semester_id == r.semester_id).first()
                    cr = course.credit_units if course else 0
                    if r.status == "Registered":
                        total_cr += cr
                    data.append({
                        "Course": course.course_code if course else "-",
                        "Title": course.title if course else "-",
                        "Credits": cr,
                        "Session": sess.name if sess else "-",
                        "Semester": sem.name if sem else "-",
                        "Status": r.status,
                    })
                self.table.set_data(data)
                self.summary.setText(f"{len(regs)} registration(s) | {total_cr} credit units this term")
        except Exception as e:
            logger.error(f"Error loading courses: {e}")
            notify_error(self, "Error", str(e))
