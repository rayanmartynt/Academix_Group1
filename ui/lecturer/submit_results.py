"""Lecturer result submission - calculate and submit results for assigned courses."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QCheckBox
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.results.calculation_engine import ResultCalculationEngine
from services.results.workflow_service import ResultWorkflowService
from database.models.lecturer import Lecturer
from database.models.lecturer_assignment import LecturerCourseAssignment
from database.models.course import Course
from database.models.course_result import CourseResult
from database.models.course_registration import CourseRegistration
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.student import Student
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class LecturerSubmitResultsWidget(QWidget):
    """Lecturer calculates results for assigned courses and submits them."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        self.results = []
        self._build()
        self.load_assignments()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)
        layout.setSpacing(Theme.SPACING_MD)

        title = QLabel("Submit Results")
        title.setProperty("title", True)
        layout.addWidget(title)

        # Filters
        filter_row = QHBoxLayout()
        self.course_combo = QComboBox()
        self.session_combo = QComboBox()
        self.semester_combo = QComboBox()
        for label, combo in [("Course:", self.course_combo),
                             ("Session:", self.session_combo),
                             ("Semester:", self.semester_combo)]:
            filter_row.addWidget(QLabel(label))
            combo.setMinimumWidth(200)
            filter_row.addWidget(combo)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        # Buttons
        btn_row = QHBoxLayout()
        calc_btn = PrimaryButton("Calculate & Save Results")
        calc_btn.clicked.connect(self.calculate_results)
        btn_row.addWidget(calc_btn)

        self.select_all = QCheckBox("Select All")
        self.select_all.stateChanged.connect(self._toggle_all)
        btn_row.addWidget(self.select_all)

        submit_btn = PrimaryButton("Submit Selected")
        submit_btn.clicked.connect(self.submit_results)
        btn_row.addWidget(submit_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.table = DataTable()
        self.table.set_columns([
            "Select", "Student", "Number", "Score", "Grade", "Points", "Credits", "Status"
        ])
        layout.addWidget(self.table)

        self.info = QLabel("")
        self.info.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(self.info)

    def _toggle_all(self, state):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item:
                item.setCheckState(Qt.CheckState.Checked if state else Qt.CheckState.Unchecked)

    def load_assignments(self):
        """Load lecturer's assigned courses + sessions/semesters."""
        try:
            with get_session() as session:
                lec = session.query(Lecturer).filter(Lecturer.user_id == self.user_id).first()
                if not lec:
                    return
                assignments = session.query(LecturerCourseAssignment).filter(
                    LecturerCourseAssignment.lecturer_id == lec.lecturer_id).all()

                sessions = {s.session_id: s for s in session.query(AcademicSession).all()}
                semesters = {s.semester_id: s for s in session.query(Semester).all()}
                courses = {c.course_id: c for c in session.query(Course).all()}

                self.course_combo.clear()
                self._assignments = assignments
                for a in assignments:
                    c = courses.get(a.course_id)
                    if not c:
                        continue
                    sess = sessions.get(a.session_id)
                    sem = semesters.get(a.semester_id)
                    label = f"{c.course_code} - {c.title} | {sess.name if sess else '?'} / {sem.name if sem else '?'}"
                    self.course_combo.addItem(label, {
                        "course_id": a.course_id,
                        "session_id": a.session_id,
                        "semester_id": a.semester_id,
                    })

                self.session_combo.clear()
                seen = set()
                for a in assignments:
                    if a.session_id not in seen:
                        seen.add(a.session_id)
                        s = sessions.get(a.session_id)
                        self.session_combo.addItem(s.name if s else str(a.session_id), a.session_id)
                self.semester_combo.clear()
                seen = set()
                for a in assignments:
                    if a.semester_id not in seen:
                        seen.add(a.semester_id)
                        s = semesters.get(a.semester_id)
                        self.semester_combo.addItem(s.name if s else str(a.semester_id), a.semester_id)

                self.course_combo.currentIndexChanged.connect(self.load_results)
                self.session_combo.currentIndexChanged.connect(self.load_results)
                self.semester_combo.currentIndexChanged.connect(self.load_results)
                self.load_results()
        except Exception as e:
            logger.error(f"Error loading assignments: {e}")
            notify_error(self, "Error", str(e))

    def _selected_ids(self):
        data = self.course_combo.currentData()
        return (data["course_id"], data["session_id"], data["semester_id"]) if data else (None, None, None)

    def load_results(self, *args):
        cid, sid, semid = self._selected_ids()
        if not all([cid, sid, semid]):
            self.results = []
            self.table.set_data([])
            return
        try:
            with get_session() as session:
                engine = ResultCalculationEngine(session)
                results = engine.get_course_results(cid, sid, semid)
                self.results = results
                self._display(results)
        except Exception as e:
            logger.error(f"Error loading results: {e}")

    def _display(self, results):
        data = []
        with get_session() as session:
            for r in results:
                reg = session.query(CourseRegistration).filter(
                    CourseRegistration.registration_id == r.registration_id).first()
                student = session.query(Student).filter(
                    Student.student_id == reg.student_id).first() if reg else None
                data.append({
                    "Select": "",
                    "Student": student.full_name if student else "-",
                    "Number": student.student_number if student else "-",
                    "Score": f"{r.total_score:.1f}" if r.total_score is not None else "-",
                    "Grade": r.grade_symbol or "-",
                    "Points": r.grade_points if r.grade_points is not None else "-",
                    "Credits": r.credit_units or 0,
                    "Status": r.status,
                })
        self.table.set_data(data)
        # Add checkboxes to column 0
        for row in range(self.table.rowCount()):
            from PyQt6.QtWidgets import QTableWidgetItem
            item = QTableWidgetItem()
            item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.table.setItem(row, 0, item)
        self.info.setText(f"{len(results)} result(s) loaded")

    def calculate_results(self):
        cid, sid, semid = self._selected_ids()
        if not all([cid, sid, semid]):
            notify_warning(self, "Warning", "Select a course assignment first")
            return
        try:
            with get_session() as session:
                engine = ResultCalculationEngine(session)
                summary = engine.calculate_and_save_results(cid, sid, semid)
            notify_info(self, "Success",
                                    f"Calculated {summary.get('calculated', 0)} result(s), "
                                    f"saved {summary.get('saved', 0)}")
            self.load_results()
        except Exception as e:
            notify_error(self, "Error", str(e))

    def submit_results(self):
        # Collect checked result IDs (table rows match self.results order)
        selected_ids = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked and row < len(self.results):
                selected_ids.append(self.results[row].result_id)
        if not selected_ids:
            notify_warning(self, "Warning", "Select at least one result to submit")
            return
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                service.submit_results(selected_ids, self.user_id)
            notify_info(self, "Success",
                                    f"{len(selected_ids)} result(s) submitted for review")
            self.load_results()
        except Exception as e:
            notify_error(self, "Error", str(e))
