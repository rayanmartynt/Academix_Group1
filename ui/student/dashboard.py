"""Student dashboard - personal academic overview."""
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QFrame,
    QPushButton, QFileDialog
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.cards import StatCard, InfoCard
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.results.workflow_service import ResultWorkflowService
from database.models.student import Student
from database.models.course_registration import CourseRegistration
from database.models.course_result import CourseResult
from database.models.course import Course
import logging

logger = logging.getLogger(__name__)


class StudentDashboardWidget(QWidget):
    """Student-facing dashboard with personal stats."""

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

        # Profile photo row
        photo_row = QHBoxLayout()
        self.photo_label = QLabel()
        self.photo_label.setFixedSize(72, 72)
        self.photo_label.setStyleSheet("border: 1px solid #CBD5E0; border-radius: 36px;")
        self.photo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_label.setText("No photo")
        photo_row.addWidget(self.photo_label)
        photo_row.addSpacing(Theme.SPACING_MD)
        self.photo_btn = QPushButton("Change Photo")
        self.photo_btn.setProperty("secondary", True)
        self.photo_btn.clicked.connect(self.upload_photo)
        photo_row.addWidget(self.photo_btn)
        photo_row.addStretch()
        layout.addLayout(photo_row)

        grid = QHBoxLayout()
        grid.setSpacing(Theme.SPACING_MD)
        self.card_courses = self._card(grid, "Registered Courses", "0")
        self.card_results = self._card(grid, "Published Results", "0")
        self.card_credits = self._card(grid, "Credit Units", "0")
        self.card_gpa = self._card(grid, "CGPA", "-")
        layout.addLayout(grid)

        self.info = InfoCard("Academic Status", "-", "")
        layout.addWidget(self.info)

        layout.addWidget(QLabel("Recent Published Results").setProperty("heading", True) or QLabel("Recent Published Results"))
        self.recent = DataTable()
        self.recent.set_columns(["Course", "Score", "Grade", "Credits"])
        self.recent.setMaximumHeight(220)
        layout.addWidget(self.recent)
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

    def _set_info(self, text):
        labels = self.info.findChildren(QLabel)
        if len(labels) >= 2:
            labels[1].setText(text)

    def _load_photo(self, path):
        if path and os.path.exists(path):
            pix = QPixmap(path).scaled(72, 72, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                       Qt.TransformationMode.SmoothTransformation)
            self.photo_label.setPixmap(pix)
            self.photo_label.setText("")
        else:
            self.photo_label.setPixmap(QPixmap())
            self.photo_label.setText("No photo")

    def upload_photo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose Profile Photo", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if not path:
            return
        try:
            upload_dir = os.path.join(os.path.dirname(os.path.dirname(
                os.path.dirname(os.path.abspath(__file__)))), "uploads", "photos")
            os.makedirs(upload_dir, exist_ok=True)
            ext = os.path.splitext(path)[1]
            dest = os.path.join(upload_dir, f"student_{self.user_id}{ext}")
            import shutil
            shutil.copy2(path, dest)
            with get_session() as session:
                student = session.query(Student).filter(
                    Student.user_id == self.user_id).first()
                if not student:
                    from ui.shared.components.notifications import notify_error
                    notify_error(self, "Error", "No student profile found")
                    return
                student.photo_path = dest
                session.commit()
            self._load_photo(dest)
        except Exception as e:
            logger.error(f"Photo upload error: {e}")

    def load_data(self):
        try:
            with get_session() as session:
                student = session.query(Student).filter(Student.user_id == self.user_id).first()
                if not student:
                    self.welcome.setText("Welcome")
                    self._set_info("No student profile found - contact the admin office")
                    return

                self.welcome.setText(f"Welcome, {student.first_name} {student.last_name}")
                self._load_photo(student.photo_path)
                from database.models.programme import Programme
                prog = "-"
                if student.programme_id:
                    p = session.query(Programme).filter(
                        Programme.programme_id == student.programme_id).first()
                    prog = p.name if p else "-"
                lvl = student.current_level or "-"
                content = self.info.findChildren(QLabel)
                if len(content) >= 2:
                    content[1].setText(
                        f"{student.student_number} | {prog} | Level {lvl} | {student.status}")

                regs = session.query(CourseRegistration).filter(
                    CourseRegistration.student_id == student.student_id,
                    CourseRegistration.status == "Registered").all()
                self._set(self.card_courses, str(len(regs)))

                service = ResultWorkflowService(session)
                results = service.get_student_results(self.user_id, published_only=True)
                self._set(self.card_results, str(len(results)))

                total_cr = sum((r.credit_units or 0) for r in results)
                total_pts = sum((r.credit_units or 0) * (r.grade_points or 0) for r in results)
                self._set(self.card_credits, str(total_cr))
                cgpa = total_pts / total_cr if total_cr else 0
                self._set(self.card_gpa, f"{cgpa:.2f}")

                # Recent results
                rows = []
                for r in results[:10]:
                    reg = session.query(CourseRegistration).filter(
                        CourseRegistration.registration_id == r.registration_id).first()
                    course = session.query(Course).filter(Course.course_id == reg.course_id).first() if reg else None
                    rows.append({
                        "Course": course.course_code if course else "-",
                        "Score": f"{r.total_score:.1f}" if r.total_score is not None else "-",
                        "Grade": r.grade_symbol or "-",
                        "Credits": r.credit_units or 0,
                    })
                self.recent.set_data(rows)
        except Exception as e:
            logger.error(f"Student dashboard error: {e}")
