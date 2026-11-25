"""Lecturer's assigned courses view."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from ui.shared.styles.theme import Theme
from ui.shared.components.tables import DataTable
from config.database import get_session
from database.models.lecturer import Lecturer
from database.models.lecturer_assignment import LecturerCourseAssignment
from database.models.course import Course
from database.models.course_registration import CourseRegistration
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class LecturerCoursesWidget(QWidget):
    """Shows courses assigned to the lecturer with roster sizes."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("My Assigned Courses")
        title.setProperty("title", True)
        layout.addWidget(title)

        self.table = DataTable()
        self.table.set_columns([
            "Course", "Title", "Credits", "Session", "Semester", "Students"
        ])
        layout.addWidget(self.table)
        self.load()

    def load(self):
        try:
            with get_session() as session:
                lec = session.query(Lecturer).filter(Lecturer.user_id == self.user_id).first()
                if not lec:
                    self.table.set_data([])
                    return
                assignments = session.query(LecturerCourseAssignment).filter(
                    LecturerCourseAssignment.lecturer_id == lec.lecturer_id).all()

                sess_names = {s.session_id: s.name for s in session.query(AcademicSession).all()}
                sem_names = {s.semester_id: s.name for s in session.query(Semester).all()}

                data = []
                for a in assignments:
                    course = session.query(Course).filter(Course.course_id == a.course_id).first()
                    students = session.query(CourseRegistration).filter(
                        CourseRegistration.course_id == a.course_id,
                        CourseRegistration.session_id == a.session_id,
                        CourseRegistration.semester_id == a.semester_id,
                        CourseRegistration.status == "Registered").count()
                    data.append({
                        "Course": course.course_code if course else "-",
                        "Title": course.title if course else "-",
                        "Credits": course.credit_units if course else 0,
                        "Session": sess_names.get(a.session_id, str(a.session_id)),
                        "Semester": sem_names.get(a.semester_id, str(a.semester_id)),
                        "Students": students,
                    })
                self.table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading lecturer courses: {e}")
            notify_error(self, "Error", str(e))
