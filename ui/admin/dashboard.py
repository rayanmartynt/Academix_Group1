"""
Administrator Dashboard - institutional overview with live statistics.
"""
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.cards import StatCard, InfoCard
from ui.shared.components.tables import DataTable
from config.database import get_session
from database.models.user import User
from database.models.student import Student
from database.models.lecturer import Lecturer
from database.models.examination_officer import ExaminationOfficer
from database.models.course import Course
from database.models.course_registration import CourseRegistration
from database.models.course_result import CourseResult
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.audit_log import AuditLog
from database.models.result_appeal import ResultAppeal
import logging

logger = logging.getLogger(__name__)


class AdminDashboardWidget(QWidget):
    """Administrator dashboard with key institutional metrics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.load_data()

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)
        layout.setSpacing(Theme.SPACING_LG)

        # Header
        header = QVBoxLayout()
        title = QLabel("Administrator Dashboard")
        title.setProperty("title", True)
        header.addWidget(title)
        self.date_label = QLabel("")
        self.date_label.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        header.addWidget(self.date_label)
        layout.addLayout(header)

        # Stats grid - row 1: people
        people_grid = QHBoxLayout()
        people_grid.setSpacing(Theme.SPACING_MD)
        self.card_students = self._stat_card(people_grid, "Students", "0")
        self.card_lecturers = self._stat_card(people_grid, "Lecturers", "0")
        self.card_officers = self._stat_card(people_grid, "Officers", "0")
        self.card_users = self._stat_card(people_grid, "Total Users", "0")
        layout.addLayout(people_grid)

        # Stats grid - row 2: academics
        acad_grid = QHBoxLayout()
        acad_grid.setSpacing(Theme.SPACING_MD)
        self.card_courses = self._stat_card(acad_grid, "Active Courses", "0")
        self.card_registrations = self._stat_card(acad_grid, "Registrations", "0")
        self.card_results = self._stat_card(acad_grid, "Results", "0")
        self.card_published = self._stat_card(acad_grid, "Published", "0")
        layout.addLayout(acad_grid)

        # Stats grid - row 3: workflow attention
        work_grid = QHBoxLayout()
        work_grid.setSpacing(Theme.SPACING_MD)
        self.card_pending = self._stat_card(work_grid, "Awaiting Review", "0")
        self.card_appeals = self._stat_card(work_grid, "Open Appeals", "0")
        self.card_avg_score = self._stat_card(work_grid, "Avg Score", "-")
        layout.addLayout(work_grid)

        # Current term info
        term_card = InfoCard("Current Term",
                             "-", "")
        layout.addWidget(term_card)
        self.term_card_content = term_card

        # Recent activity
        activity_label = QLabel("Recent Activity")
        activity_label.setProperty("heading", True)
        layout.addWidget(activity_label)

        self.activity_table = DataTable()
        self.activity_table.set_columns(["Time", "User", "Action", "Entity"])
        self.activity_table.setMinimumHeight(180)
        layout.addWidget(self.activity_table)

        layout.addStretch()

    def _stat_card(self, layout, title, value):
        card = StatCard(title, value)
        card.setMinimumHeight(110)
        layout.addWidget(card)
        return card

    def _set_card(self, card, value, subtitle=None):
        # Rebuild card text - StatCard stores labels internally; recreate value label
        card.value = value
        card.subtitle = subtitle
        # Find value label (second QLabel) and update
        labels = card.findChildren(QLabel)
        if len(labels) >= 2:
            labels[1].setText(value)
        if subtitle and len(labels) >= 3:
            labels[2].setText(subtitle)

    def load_data(self):
        try:
            with get_session() as session:
                self.date_label.setText(
                    f"{datetime.now().strftime('%A, %d %B %Y')}")

                # People counts
                students = session.query(Student).count()
                lecturers = session.query(Lecturer).count()
                officers = session.query(ExaminationOfficer).count()
                users = session.query(User).count()

                # Academic counts
                courses = session.query(Course).filter(Course.status == "Active").count()
                regs = session.query(CourseRegistration).filter(
                    CourseRegistration.status == "Registered").count()
                results = session.query(CourseResult).count()
                published = session.query(CourseResult).filter(
                    CourseResult.status == "Published").count()

                # Workflow counts
                pending = session.query(CourseResult).filter(
                    CourseResult.status.in_(["Submitted", "Under Review"])).count()
                appeals = session.query(ResultAppeal).filter(
                    ResultAppeal.status.in_(["Submitted", "Under Review"])).count()

                avg = session.query(CourseResult.total_score).filter(
                    CourseResult.total_score.isnot(None)).all()
                avg_score = sum(r[0] for r in avg) / len(avg) if avg else 0

                self._set_card(self.card_students, str(students))
                self._set_card(self.card_lecturers, str(lecturers))
                self._set_card(self.card_officers, str(officers))
                self._set_card(self.card_users, str(users))
                self._set_card(self.card_courses, str(courses))
                self._set_card(self.card_registrations, str(regs))
                self._set_card(self.card_results, str(results))
                self._set_card(self.card_published, str(published))
                self._set_card(self.card_pending, str(pending))
                self._set_card(self.card_appeals, str(appeals))
                self._set_card(self.card_avg_score, f"{avg_score:.1f}")

                # Current term info
                sess = session.query(AcademicSession).filter(
                    AcademicSession.is_current == True).first()
                sem = session.query(Semester).filter(
                    Semester.is_current == True).first()
                term_text = []
                if sess:
                    term_text.append(f"Session: {sess.name}")
                if sem:
                    term_text.append(f"Semester: {sem.name}")
                if not term_text:
                    term_text.append("No current session/semester set")
                content_label = self.term_card_content.findChildren(QLabel)[1]
                content_label.setText("  |  ".join(term_text))

                # Recent activity (last 10 audit logs)
                logs = session.query(AuditLog).order_by(
                    AuditLog.timestamp.desc()).limit(10).all()
                usernames = {u.user_id: u.username for u in session.query(User).all()}
                data = [{
                    "Time": l.timestamp.strftime("%Y-%m-%d %H:%M") if l.timestamp else "-",
                    "User": usernames.get(l.user_id, str(l.user_id)),
                    "Action": l.action,
                    "Entity": f"{l.entity_type} #{l.entity_id}",
                } for l in logs]
                self.activity_table.set_data(data)

        except Exception as e:
            logger.error(f"Dashboard load error: {e}")
