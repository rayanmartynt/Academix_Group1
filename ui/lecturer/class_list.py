"""Lecturer class list - student cards per assigned course with assessment progress."""
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QFrame,
    QGridLayout, QPushButton, QDialog, QComboBox
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import SecondaryButton
from config.database import get_session
from database.models.lecturer import Lecturer
from database.models.lecturer_assignment import LecturerCourseAssignment
from database.models.course import Course
from database.models.course_registration import CourseRegistration
from database.models.student import Student
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
from database.models.assessment import Assessment
from database.models.assessment_score import AssessmentScore
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import logging

logger = logging.getLogger(__name__)

TYPES = ["Assignment", "Test", "Project", "Final Examination", "Practical", "Quiz"]


class ClassListWidget(QWidget):
    """Student cards for each course the lecturer teaches."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)
        self.container = QWidget()
        scroll.setWidget(self.container)
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                          Theme.SPACING_LG, Theme.SPACING_LG)
        self.load()

    def load(self):
        try:
            with get_session() as session:
                lec = session.query(Lecturer).filter(Lecturer.user_id == self.user_id).first()
                if not lec:
                    self.main_layout.addWidget(QLabel("No lecturer profile found"))
                    return
                assignments = session.query(LecturerCourseAssignment).filter(
                    LecturerCourseAssignment.lecturer_id == lec.lecturer_id).all()
                if not assignments:
                    self.main_layout.addWidget(QLabel("No courses assigned"))
                    return
                for a in assignments:
                    course = session.query(Course).filter(Course.course_id == a.course_id).first()
                    sess = session.query(AcademicSession).filter(
                        AcademicSession.session_id == a.session_id).first()
                    sem = session.query(Semester).filter(
                        Semester.semester_id == a.semester_id).first()
                    header = QLabel(
                        f"{course.course_code if course else '?'} - {course.title if course else '?'}  "
                        f"({sess.name if sess else '?'} / {sem.name if sem else '?'})")
                    header.setProperty("heading", True)
                    self.main_layout.addWidget(header)

                    regs = session.query(CourseRegistration).filter(
                        CourseRegistration.course_id == a.course_id,
                        CourseRegistration.session_id == a.session_id,
                        CourseRegistration.semester_id == a.semester_id,
                        CourseRegistration.status == "Registered").all()

                    grid_widget = QWidget()
                    grid = QGridLayout(grid_widget)
                    grid.setSpacing(Theme.SPACING_MD)
                    for i, reg in enumerate(regs):
                        student = session.query(Student).filter(
                            Student.student_id == reg.student_id).first()
                        if student:
                            grid.addWidget(self._card(session, student, reg, a), i // 4, i % 4)
                    self.main_layout.addWidget(grid_widget)
                self.main_layout.addStretch()
        except Exception as e:
            logger.error(f"Class list error: {e}")
            self.main_layout.addWidget(QLabel(f"Error: {e}"))

    def _card(self, session, student, reg, assignment):
        card = QPushButton()
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setFixedSize(180, 210)
        card.setStyleSheet("""
            QPushButton { background: white; border: 1px solid #E2E8F0;
                          border-radius: 10px; text-align: center; }
            QPushButton:hover { border: 2px solid #4299E1; }
        """)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(4)

        photo = QLabel()
        photo.setFixedSize(64, 64)
        photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if student.photo_path and os.path.exists(student.photo_path):
            photo.setPixmap(QPixmap(student.photo_path).scaled(
                64, 64, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation))
        else:
            photo.setText("")
            photo.setStyleSheet("font-size: 28pt;")
        lay.addWidget(photo, alignment=Qt.AlignmentFlag.AlignCenter)

        name = QLabel(student.full_name)
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet("font-weight: bold;")
        name.setWordWrap(True)
        lay.addWidget(name)

        num = QLabel(student.student_number)
        num.setAlignment(Qt.AlignmentFlag.AlignCenter)
        num.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()}; font-size: 9pt;")
        lay.addWidget(num)

        prog = ""
        if student.programme_id:
            p = session.query(Programme).filter(
                Programme.programme_id == student.programme_id).first()
            prog = p.name if p else ""
        if prog:
            pl = QLabel(prog)
            pl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pl.setStyleSheet(f"color: {Theme.COLOR_SECONDARY.name()}; font-size: 8pt;")
            pl.setWordWrap(True)
            lay.addWidget(pl)

        card.clicked.connect(lambda: self._show_detail(student, reg, assignment))
        return card

    def _show_detail(self, student, reg, assignment):
        """Dialog: student info + per-assessment-type submission status."""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Student Profile - {student.full_name}")
        dialog.resize(480, 420)
        lay = QVBoxLayout(dialog)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(10)

        # Photo + info
        top = QHBoxLayout()
        photo = QLabel()
        photo.setFixedSize(90, 90)
        photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if student.photo_path and os.path.exists(student.photo_path):
            photo.setPixmap(QPixmap(student.photo_path).scaled(
                90, 90, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation))
        else:
            photo.setText("")
            photo.setStyleSheet("font-size: 40pt;")
        top.addWidget(photo)

        info_l = QVBoxLayout()
        prog_name = level_name = "-"
        with get_session() as s:
            if student.programme_id:
                p = s.query(Programme).filter(
                    Programme.programme_id == student.programme_id).first()
                prog_name = p.name if p else "-"
            if student.level_id:
                lv = s.query(AcademicLevel).filter(
                    AcademicLevel.level_id == student.level_id).first()
                level_name = lv.name if lv else "-"
        for label, val in [
            ("Name", student.full_name),
            ("Number", student.student_number),
            ("Programme", prog_name),
            ("Level", level_name),
            ("Year", str(student.admission_year or "-")),
            ("Status", student.status),
            ("Phone", student.phone or "-"),
        ]:
            row = QLabel(f"<b>{label}:</b> {val}")
            info_l.addWidget(row)
        top.addLayout(info_l)
        lay.addLayout(top)

        lay.addWidget(QLabel("<b>Assessment Submission Status</b>"))

        with get_session() as s:
            # assessments for this course/term
            assessments = s.query(Assessment).filter(
                Assessment.course_id == assignment["course_id"],
                Assessment.session_id == assignment["session_id"],
                Assessment.semester_id == assignment["semester_id"],
                Assessment.status == "Active").all()
            # scores for this student
            scores = {sc.assessment_id: sc for sc in s.query(AssessmentScore).join(
                CourseRegistration,
                AssessmentScore.registration_id == CourseRegistration.registration_id
            ).filter(
                CourseRegistration.student_id == student.student_id,
                AssessmentScore.assessment_id.in_([a.assessment_id for a in assessments])
            ).all()} if assessments else {}

            status_lay = QVBoxLayout()
            for t in TYPES:
                tas = [a for a in assessments if a.type == t]
                if not tas:
                    continue
                done = sum(1 for a in tas if a.assessment_id in scores)
                total = len(tas)
                mark = "" if done == total else ("◐" if done else "")
                row = QLabel(f"{mark}  {t}: {done}/{total} submitted")
                status_lay.addWidget(row)
            if not assessments:
                status_lay.addWidget(QLabel("No assessments defined for this course yet"))
            lay.addLayout(status_lay)

        close_btn = SecondaryButton("Close")
        close_btn.clicked.connect(dialog.accept)
        lay.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignRight)
        dialog.exec()
