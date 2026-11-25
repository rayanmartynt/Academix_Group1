"""Officer tools: outstanding results, appeals management, transcript generation."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDialog,
    QLineEdit, QFileDialog
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton
from ui.shared.components.tables import DataTable
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.notifications import notify_info, notify_warning, notify_error
from config.database import get_session
from services.results.workflow_service import ResultWorkflowService
from services.transcripts.transcript_service import TranscriptService
from config.settings import BACKUP_DIR
from database.models.course_result import CourseResult
from database.models.result_appeal import ResultAppeal
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.student import Student
from database.models.user import User
import os
import logging

logger = logging.getLogger(__name__)


def _reg_context(session, result):
    reg = session.query(CourseRegistration).filter(
        CourseRegistration.registration_id == result.registration_id).first()
    course = session.query(Course).filter(
        Course.course_id == reg.course_id).first() if reg else None
    student = session.query(Student).filter(
        Student.student_id == reg.student_id).first() if reg else None
    return reg, course, student


class OutstandingResultsWidget(QWidget):
    """Registrations that have no result yet - follow up with lecturers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)
        title = QLabel("Outstanding Results")
        title.setProperty("title", True)
        layout.addWidget(title)
        info = QLabel("Registered students with no calculated/submitted result.")
        info.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(info)

        self.table = DataTable()
        self.table.set_columns(["Student", "Number", "Course", "Session", "Semester", "Status"])
        layout.addWidget(self.table)
        self.load()

    def load(self):
        try:
            with get_session() as session:
                regs = session.query(CourseRegistration).filter(
                    CourseRegistration.status == "Registered").all()
                rows = []
                for reg in regs:
                    result = session.query(CourseResult).filter(
                        CourseResult.registration_id == reg.registration_id).first()
                    if result and result.status not in ("Draft",):
                        continue
                    student = session.query(Student).filter(
                        Student.student_id == reg.student_id).first()
                    course = session.query(Course).filter(
                        Course.course_id == reg.course_id).first()
                    rows.append({
                        "Student": student.full_name if student else "-",
                        "Number": student.student_number if student else "-",
                        "Course": f"{course.course_code} - {course.title}" if course else "-",
                        "Session": str(reg.session_id),
                        "Semester": str(reg.semester_id),
                        "Status": result.status if result else "No result",
                    })
                self.table.set_data(rows)
        except Exception as e:
            logger.error(f"Error loading outstanding: {e}")


class AppealsWidget(QWidget):
    """Review and resolve student appeals."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)
        title = QLabel("Result Appeals")
        title.setProperty("title", True)
        layout.addWidget(title)

        btn_row = QHBoxLayout()
        resolve_btn = PrimaryButton("Resolve Selected")
        resolve_btn.clicked.connect(self.resolve_appeal)
        btn_row.addWidget(resolve_btn)
        refresh = SecondaryButton("Refresh")
        refresh.clicked.connect(self.load)
        btn_row.addWidget(refresh)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.table = DataTable()
        self.table.set_columns(["ID", "Student", "Course", "Category", "Description", "Status", "Submitted"])
        layout.addWidget(self.table)
        self.appeals = []
        self.load()

    def load(self):
        try:
            with get_session() as session:
                appeals = session.query(ResultAppeal).order_by(
                    ResultAppeal.submitted_at.desc()).all()
                self.appeals = appeals
                rows = []
                for a in appeals:
                    student = session.query(Student).filter(
                        Student.student_id == a.student_id).first()
                    course = session.query(Course).filter(
                        Course.course_id == a.course_id).first()
                    rows.append({
                        "ID": a.appeal_id,
                        "Student": student.full_name if student else "-",
                        "Course": course.course_code if course else "-",
                        "Category": a.category,
                        "Description": (a.description or "")[:80],
                        "Status": a.status,
                        "Submitted": a.submitted_at.strftime("%Y-%m-%d") if a.submitted_at else "-",
                    })
                self.table.set_data(rows)
        except Exception as e:
            logger.error(f"Error loading appeals: {e}")

    def resolve_appeal(self):
        data = self.table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Select an appeal first")
            return
        appeal = next((a for a in self.appeals if a.appeal_id == data["ID"]), None)
        if not appeal:
            return
        dialog = FormDialog("Resolve Appeal", {
            "resolution": "Resolution notes",
            "status": "Final status (Resolved/Rejected)",
        }, self)
        dialog.set_combo("status", ["Resolved", "Rejected"], "Resolved")
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.result_data
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                service.resolve_appeal(appeal.appeal_id, self.user_id,
                                       d["resolution"], d["status"])
            notify_info(self, "Success", "Appeal resolved")
            self.load()
        except Exception as e:
            notify_error(self, "Error", str(e))


class OfficerTranscriptsWidget(QWidget):
    """Generate official transcripts for any student."""

    def __init__(self, user_id: int = None, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)
        title = QLabel("Transcript Generation")
        title.setProperty("title", True)
        layout.addWidget(title)

        row = QHBoxLayout()
        row.addWidget(QLabel("Student:"))
        self.student_combo = self._combo()
        row.addWidget(self.student_combo)
        gen_btn = PrimaryButton("Generate PDF")
        gen_btn.clicked.connect(self.generate)
        row.addWidget(gen_btn)
        row.addStretch()
        layout.addLayout(row)

        self.table = DataTable()
        self.table.set_columns(["Reference", "Type", "Generated"])
        layout.addWidget(self.table)
        self.students = []
        self.load()

    def _combo(self):
        from PyQt6.QtWidgets import QComboBox
        c = QComboBox()
        c.setMinimumWidth(320)
        return c

    def load(self):
        try:
            with get_session() as session:
                students = session.query(Student).all()
                self.students = students
                self.student_combo.clear()
                for s in students:
                    self.student_combo.addItem(
                        f"{s.student_number} - {s.full_name}", s.student_id)
                # recent transcripts
                from database.models.transcript import Transcript
                rows = session.query(Transcript).order_by(
                    Transcript.generated_at.desc()).limit(50).all()
                self.table.set_data([{
                    "Reference": t.reference_number or "-",
                    "Type": t.type,
                    "Generated": t.generated_at.strftime("%Y-%m-%d %H:%M") if t.generated_at else "-",
                } for t in rows])
        except Exception as e:
            logger.error(f"Error loading transcripts: {e}")

    def generate(self):
        sid = self.student_combo.currentData()
        if not sid:
            notify_warning(self, "Warning", "Select a student")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Transcript", f"transcript_{sid}.pdf", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            with get_session() as session:
                svc = TranscriptService(session)
                result = svc.generate_transcript(sid, path, requested_by=self.user_id)
            notify_info(self, "Success", f"Transcript saved: {path}")
            self.load()
        except Exception as e:
            notify_error(self, "Error", str(e))
