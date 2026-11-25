"""Examination Officer dashboard."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QFrame
)
from ui.shared.styles.theme import Theme
from ui.shared.components.cards import StatCard, InfoCard
from ui.shared.components.tables import DataTable
from config.database import get_session
from database.models.course_result import CourseResult
from database.models.result_appeal import ResultAppeal
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.student import Student
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import logging

logger = logging.getLogger(__name__)


class OfficerDashboardWidget(QWidget):
    """Officer-facing dashboard: workflow queue, appeals, term info."""

    def __init__(self, parent=None):
        super().__init__(parent)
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

        title = QLabel("Examination Officer Dashboard")
        title.setProperty("title", True)
        layout.addWidget(title)

        grid = QHBoxLayout()
        grid.setSpacing(Theme.SPACING_MD)
        self.c1 = self._card(grid, "Awaiting Review", "0")
        self.c2 = self._card(grid, "Approved (Unpublished)", "0")
        self.c3 = self._card(grid, "Published", "0")
        self.c4 = self._card(grid, "Open Appeals", "0")
        layout.addLayout(grid)

        self.info = InfoCard("Current Term", "-", "")
        layout.addWidget(self.info)

        layout.addWidget(QLabel("Results Awaiting Action").setProperty("heading", True)
                         or QLabel("Results Awaiting Action"))
        self.queue = DataTable()
        self.queue.set_columns(["Course", "Student", "Score", "Grade", "Status"])
        self.queue.setMaximumHeight(240)
        layout.addWidget(self.queue)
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
                pending = session.query(CourseResult).filter(
                    CourseResult.status.in_(["Submitted", "Under Review"])).count()
                approved = session.query(CourseResult).filter(
                    CourseResult.status == "Approved").count()
                published = session.query(CourseResult).filter(
                    CourseResult.status == "Published").count()
                appeals = session.query(ResultAppeal).filter(
                    ResultAppeal.status.in_(["Submitted", "Under Review"])).count()
                self._set(self.c1, str(pending))
                self._set(self.c2, str(approved))
                self._set(self.c3, str(published))
                self._set(self.c4, str(appeals))

                sess = session.query(AcademicSession).filter(
                    AcademicSession.is_current == True).first()
                sem = session.query(Semester).filter(
                    Semester.is_current == True).first()
                content = self.info.findChildren(QLabel)
                if len(content) >= 2:
                    content[1].setText(
                        f"{sess.name if sess else '-'} / {sem.name if sem else '-'}")

                # Queue preview
                results = session.query(CourseResult).filter(
                    CourseResult.status.in_(["Submitted", "Under Review"])).limit(20).all()
                rows = []
                for r in results:
                    reg = session.query(CourseRegistration).filter(
                        CourseRegistration.registration_id == r.registration_id).first()
                    course = session.query(Course).filter(
                        Course.course_id == reg.course_id).first() if reg else None
                    student = session.query(Student).filter(
                        Student.student_id == reg.student_id).first() if reg else None
                    rows.append({
                        "Course": course.course_code if course else "-",
                        "Student": student.full_name if student else "-",
                        "Score": f"{r.total_score:.1f}" if r.total_score is not None else "-",
                        "Grade": r.grade_symbol or "-",
                        "Status": r.status,
                    })
                self.queue.set_data(rows)
        except Exception as e:
            logger.error(f"Officer dashboard error: {e}")
