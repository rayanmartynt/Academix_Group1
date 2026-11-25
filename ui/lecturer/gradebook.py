"""Lecturer gradebook - enter assessment scores for assigned course students."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDoubleValidator
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton
from config.database import get_session
from services.assessments.score_service import AssessmentScoreService
from database.models.lecturer import Lecturer
from database.models.lecturer_assignment import LecturerCourseAssignment
from database.models.course import Course
from database.models.assessment import Assessment
from database.models.course_registration import CourseRegistration
from database.models.student import Student
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)

ASSESSMENT_TYPES = ["Assignment", "Test", "Project", "Final Examination", "Practical", "Quiz"]


class LecturerGradebookWidget(QWidget):
    """Score entry for the lecturer's single assigned course."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.assignment = None
        self._build()
        self.load_assignment()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)
        layout.setSpacing(Theme.SPACING_MD)

        title = QLabel("Gradebook - Score Entry")
        title.setProperty("title", True)
        layout.addWidget(title)

        # Assignment/course info + assessment picker
        row = QHBoxLayout()
        self.course_label = QLabel("Course: -")
        self.course_label.setStyleSheet(f"font-weight: bold; color: {Theme.COLOR_PRIMARY.name()};")
        row.addWidget(self.course_label)
        row.addStretch()

        row.addWidget(QLabel("Assessment Type:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(ASSESSMENT_TYPES)
        self.type_combo.currentTextChanged.connect(self.load_assessments)
        row.addWidget(self.type_combo)

        row.addWidget(QLabel("Assessment:"))
        self.assessment_combo = QComboBox()
        self.assessment_combo.setMinimumWidth(220)
        self.assessment_combo.currentIndexChanged.connect(self.load_roster)
        row.addWidget(self.assessment_combo)
        layout.addLayout(row)

        info = QLabel("Enter scores (0 to max). Leave blank to skip a student.")
        info.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(info)

        # Score grid
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Student", "Number", "Max Score", "Score", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(30)
        self.table.setEditTriggers(QTableWidget.EditTrigger.DoubleClicked
                                   | QTableWidget.EditTrigger.SelectedClicked
                                   | QTableWidget.EditTrigger.AnyKeyPressed)
        layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        save_btn = PrimaryButton("Save Scores")
        save_btn.clicked.connect(self.save_scores)
        btn_row.addWidget(save_btn)
        clear_btn = SecondaryButton("Clear")
        clear_btn.clicked.connect(lambda: self.table.clearContents())
        btn_row.addWidget(clear_btn)
        self.status_label = QLabel("")
        self.status_label.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        btn_row.addWidget(self.status_label)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def load_assignment(self):
        """Load the lecturer's single course assignment."""
        try:
            with get_session() as session:
                lec = session.query(Lecturer).filter(Lecturer.user_id == self.user_id).first()
                if not lec:
                    self.course_label.setText("No lecturer profile found")
                    return
                a = session.query(LecturerCourseAssignment).filter(
                    LecturerCourseAssignment.lecturer_id == lec.lecturer_id).first()
                if not a:
                    self.course_label.setText("No course assigned - contact admin")
                    return
                course = session.query(Course).filter(Course.course_id == a.course_id).first()
                sess = session.query(AcademicSession).filter(
                    AcademicSession.session_id == a.session_id).first()
                sem = session.query(Semester).filter(
                    Semester.semester_id == a.semester_id).first()
                self.assignment = {
                    "course_id": a.course_id, "session_id": a.session_id,
                    "semester_id": a.semester_id,
                    "course": course.course_code if course else "?",
                    "title": course.title if course else "?",
                    "term": f"{sess.name if sess else '?'} / {sem.name if sem else '?'}",
                }
                self.course_label.setText(
                    f"{self.assignment['course']} - {self.assignment['title']}  ({self.assignment['term']})")
                self.load_assessments()
        except Exception as e:
            logger.error(f"Error loading assignment: {e}")
            self.course_label.setText(f"Error: {e}")

    def load_assessments(self):
        """Load assessments of selected type for the assigned course."""
        self.assessment_combo.clear()
        if not self.assignment:
            return
        try:
            with get_session() as session:
                rows = session.query(Assessment).filter(
                    Assessment.course_id == self.assignment["course_id"],
                    Assessment.session_id == self.assignment["session_id"],
                    Assessment.semester_id == self.assignment["semester_id"],
                    Assessment.type == self.type_combo.currentText(),
                    Assessment.status == "Active",
                ).all()
                for a in rows:
                    self.assessment_combo.addItem(
                        f"{a.name} (max {a.max_score})", a.assessment_id)
                self.load_roster()
        except Exception as e:
            logger.error(f"Error loading assessments: {e}")

    def load_roster(self, *args):
        """Load registered students and existing scores for the assessment."""
        self.table.setRowCount(0)
        aid = self.assessment_combo.currentData()
        if not aid or not self.assignment:
            return
        try:
            with get_session() as session:
                assessment = session.query(Assessment).filter(
                    Assessment.assessment_id == aid).first()
                regs = session.query(CourseRegistration).filter(
                    CourseRegistration.course_id == self.assignment["course_id"],
                    CourseRegistration.session_id == self.assignment["session_id"],
                    CourseRegistration.semester_id == self.assignment["semester_id"],
                    CourseRegistration.status == "Registered").all()

                # existing scores
                from database.models.assessment_score import AssessmentScore
                scores = {s.registration_id: s for s in session.query(AssessmentScore).filter(
                    AssessmentScore.assessment_id == aid).all()}

                self.table.setRowCount(len(regs))
                for i, reg in enumerate(regs):
                    student = session.query(Student).filter(
                        Student.student_id == reg.student_id).first()
                    for col, text in [(0, student.full_name if student else "-"),
                                      (1, student.student_number if student else "-"),
                                      (2, str(assessment.max_score))]:
                        item = QTableWidgetItem(text)
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                        self.table.setItem(i, col, item)
                    existing = scores.get(reg.registration_id)
                    score_item = QTableWidgetItem("" if existing is None or existing.score is None else str(existing.score))
                    score_item.setData(Qt.ItemDataRole.UserRole, reg.registration_id)
                    score_item.setData(Qt.ItemDataRole.UserRole + 1,
                                       existing.score_id if existing else None)
                    score_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.table.setItem(i, 3, score_item)
                    status_item = QTableWidgetItem(
                        existing.special_status if existing and existing.special_status else "")
                    status_item.setFlags(status_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.table.setItem(i, 4, status_item)
        except Exception as e:
            logger.error(f"Error loading roster: {e}")
            notify_error(self, "Error", str(e))

    def save_scores(self):
        """Save entered scores via bulk service."""
        aid = self.assessment_combo.currentData()
        if not aid:
            notify_warning(self, "Warning", "Select an assessment first")
            return
        payload = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 3)
            if not item:
                continue
            text = item.text().strip()
            if not text:
                continue
            try:
                score = float(text)
            except ValueError:
                notify_warning(self, "Warning", f"Invalid score on row {row + 1}")
                return
            payload.append({
                "assessment_id": aid,
                "registration_id": item.data(Qt.ItemDataRole.UserRole),
                "score_id": item.data(Qt.ItemDataRole.UserRole + 1),
                "score": score,
            })
        if not payload:
            notify_info(self, "Info", "No scores entered")
            return
        try:
            with get_session() as session:
                service = AssessmentScoreService(session)
                saved = failed = 0
                errors = []
                for item_data in payload:
                    score_id = item_data.pop("score_id", None)
                    try:
                        if score_id:
                            service.update_score(score_id, {"score": item_data["score"]})
                        else:
                            service.enter_score(item_data, self.user_id)
                        saved += 1
                    except Exception as e:
                        failed += 1
                        errors.append(str(e))
                session.commit()
            self.status_label.setText(
                f"Saved {saved} score(s)" + (f", {failed} failed" if failed else ""))
            if failed:
                notify_warning(self, "Partial", "\n".join(errors[:5]))
        except Exception as e:
            notify_error(self, "Error", str(e))
