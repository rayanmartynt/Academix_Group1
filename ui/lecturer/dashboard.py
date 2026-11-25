"""Lecturer dashboard - teaching overview."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.cards import StatCard, InfoCard
from ui.shared.components.tables import DataTable
from config.database import get_session
from database.models.lecturer import Lecturer
from database.models.lecturer_assignment import LecturerCourseAssignment
from database.models.course import Course
from database.models.course_result import CourseResult
import logging

logger = logging.getLogger(__name__)


class LecturerDashboardWidget(QWidget):
    """Lecturer-facing dashboard."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self._build()
        self.load_data()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        c = QWidget()
        scroll.setWidget(c)
        layout = QVBoxLayout(c)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)
        layout.setSpacing(Theme.SPACING_LG)

        self.welcome = QLabel("Welcome")
        self.welcome.setProperty("title", True)
        layout.addWidget(self.welcome)

        grid = QHBoxLayout()
        grid.setSpacing(Theme.SPACING_MD)
        self.card_courses = self._card(grid, "My Courses", "0")
        self.card_pending = self._card(grid, "Pending Submissions", "0")
        self.card_results = self._card(grid, "Results Entered", "0")
        self.card_published = self._card(grid, "Published", "0")
        layout.addLayout(grid)

        self.info = InfoCard("Profile", "-", "‍")
        layout.addWidget(self.info)

        layout.addWidget(QLabel("My Courses").setProperty("heading", True) or QLabel("My Courses"))
        self.courses_table = DataTable()
        self.courses_table.set_columns(["Course", "Title", "Credits", "Session", "Semester"])
        self.courses_table.setMaximumHeight(200)
        layout.addWidget(self.courses_table)
        layout.addStretch()

    def _card(self, layout, title, value):
        card = StatCard(title, value)
        card.setMinimumHeight(100)
        layout.addWidget(card)
        return card

    def _set(self, card, value):
        labels = card.findChildren(QLabel)
        if len(labels) >= 2:
            labels[1].setText(value)

    def load_data(self):
        try:
            with get_session() as session:
                lec = session.query(Lecturer).filter(Lecturer.user_id == self.user_id).first()
                if not lec:
                    return
                self.welcome.setText(f"Welcome, {lec.first_name} {lec.last_name}")
                content = self.info.findChildren(QLabel)
                if len(content) >= 2:
                    content[1].setText(f"{lec.staff_number} | {lec.title or ''} {lec.first_name} {lec.last_name}".strip())

                assignments = session.query(LecturerCourseAssignment).filter(
                    LecturerCourseAssignment.lecturer_id == lec.lecturer_id).all()
                course_ids = [a.course_id for a in assignments]
                courses = {c.course_id: c for c in session.query(Course).filter(
                    Course.course_id.in_(course_ids)).all()} if course_ids else {}

                self._set(self.card_courses, str(len(assignments)))

                pending = results_count = published = 0
                if course_ids:
                    from database.models.course_registration import CourseRegistration
                    regs = session.query(CourseResult).join(
                        CourseRegistration,
                        CourseResult.registration_id == CourseRegistration.registration_id
                    ).filter(CourseRegistration.course_id.in_(course_ids)).all()
                    for r in regs:
                        if r.status in ("Draft", "Submitted", "Under Review"):
                            pending += 1
                        if r.status == "Published":
                            published += 1
                        if r.total_score is not None:
                            results_count += 1
                self._set(self.card_pending, str(pending))
                self._set(self.card_results, str(results_count))
                self._set(self.card_published, str(published))

                rows = [{
                    "Course": courses[a.course_id].course_code if a.course_id in courses else "-",
                    "Title": courses[a.course_id].title if a.course_id in courses else "-",
                    "Credits": courses[a.course_id].credit_units if a.course_id in courses else 0,
                    "Session": str(a.session_id),
                    "Semester": str(a.semester_id),
                } for a in assignments]
                self.courses_table.set_data(rows)
        except Exception as e:
            logger.error(f"Lecturer dashboard error: {e}")
