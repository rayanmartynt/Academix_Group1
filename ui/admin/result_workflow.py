"""
Result workflow UI - review, approve, publish queue for officers/admins.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QLineEdit, QDialog, QFormLayout
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.results.workflow_service import ResultWorkflowService
from database.models.course_result import CourseResult
from database.models.course_registration import CourseRegistration
from database.models.student import Student
from database.models.course import Course
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class ResultWorkflowWidget(QWidget):
    """Result review/approval/publication workflow widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.results = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("Result Workflow")
        title.setProperty("title", True)
        layout.addWidget(title)

        # Status filter
        filter_layout = QHBoxLayout()
        self.status_filter = QComboBox()
        self.status_filter.addItems([
            "Submitted", "Under Review", "Approved", "Published", "Rejected", "Draft"
        ])
        self.status_filter.currentTextChanged.connect(self.load_results)
        filter_layout.addWidget(QLabel("Status:"))
        filter_layout.addWidget(self.status_filter)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search student number or course code...")
        self.search_input.textChanged.connect(self.load_results)
        filter_layout.addWidget(self.search_input)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Toolbar
        toolbar = QHBoxLayout()
        review_btn = PrimaryButton("Start Review")
        review_btn.clicked.connect(lambda: self.transition("Under Review"))
        toolbar.addWidget(review_btn)

        approve_btn = PrimaryButton("Approve")
        approve_btn.clicked.connect(self.approve_selected)
        toolbar.addWidget(approve_btn)

        reject_btn = DangerButton("Reject")
        reject_btn.clicked.connect(self.reject_selected)
        toolbar.addWidget(reject_btn)

        publish_btn = PrimaryButton("Publish")
        publish_btn.clicked.connect(self.publish_selected)
        toolbar.addWidget(publish_btn)

        history_btn = SecondaryButton("History")
        history_btn.clicked.connect(self.show_history)
        toolbar.addWidget(history_btn)

        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_results)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Table
        self.table = DataTable()
        self.table.set_columns([
            "ID", "Student", "Course", "Total Score", "Grade", "Points", "Status", "Actions"
        ])
        layout.addWidget(self.table)

        self.load_results()

    def _current_user_id(self):
        """Placeholder - real app gets this from session."""
        return getattr(self, "current_user_id", 1)

    def load_results(self):
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                status = self.status_filter.currentText()
                results = service.get_results_by_status(status)

                query = self.search_input.text().strip().lower()
                if query:
                    filtered = []
                    for r in results:
                        ctx = service._get_result_context(r)
                        student = ctx["student"]
                        course = ctx["course"]
                        hay = f"{student.student_number if student else ''} {course.course_code if course else ''}".lower()
                        if query in hay:
                            filtered.append(r)
                    results = filtered

                self.results = results
                self.display_results(results)
        except Exception as e:
            logger.error(f"Error loading results: {e}")
            notify_error(self, "Error", f"Failed to load results: {e}")

    def display_results(self, results):
        data = []
        with get_session() as session:
            service = ResultWorkflowService(session)
            for r in results:
                ctx = service._get_result_context(r)
                student = ctx["student"]
                course = ctx["course"]
                data.append({
                    "ID": r.result_id,
                    "Student": f"{student.student_number} - {student.full_name}" if student else "N/A",
                    "Course": course.course_code if course else "N/A",
                    "Total Score": f"{r.total_score:.1f}" if r.total_score is not None else "N/A",
                    "Grade": r.grade_symbol or "N/A",
                    "Points": r.grade_points if r.grade_points is not None else "N/A",
                    "Status": r.status,
                    "Actions": "Review/Approve/Reject/Publish",
                })
        self.table.set_data(data)

    def _selected_ids(self):
        ids = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.isSelected():
                ids.append(int(item.text()))
        # Fallback: if nothing selected, use current row
        if not ids:
            current = self.table.currentRow()
            if current >= 0:
                ids.append(int(self.table.item(current, 0).text()))
        return ids

    def transition(self, target):
        ids = self._selected_ids()
        if not ids:
            notify_warning(self, "Warning", "Please select a result")
            return
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                for rid in ids:
                    service.start_review(rid, self._current_user_id())
                notify_info(self, "Success", f"{len(ids)} result(s) moved to Under Review")
                self.load_results()
        except Exception as e:
            notify_error(self, "Error", str(e))

    def approve_selected(self):
        ids = self._selected_ids()
        if not ids:
            notify_warning(self, "Warning", "Please select a result")
            return
        dialog = FormDialog("Approve Result", {"comments": "Comments (optional)"}, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        comments = dialog.result_data.get("comments")
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                for rid in ids:
                    service.approve_result(rid, self._current_user_id(), comments)
                notify_info(self, "Success", f"{len(ids)} result(s) approved")
                self.load_results()
        except Exception as e:
            notify_error(self, "Error", str(e))

    def reject_selected(self):
        ids = self._selected_ids()
        if not ids:
            notify_warning(self, "Warning", "Please select a result")
            return
        dialog = FormDialog("Reject Result", {"comments": "Reason for rejection"}, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        comments = dialog.result_data.get("comments")
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                for rid in ids:
                    service.reject_result(rid, self._current_user_id(), comments)
                notify_info(self, "Success", f"{len(ids)} result(s) rejected")
                self.load_results()
        except Exception as e:
            notify_error(self, "Error", str(e))

    def publish_selected(self):
        ids = self._selected_ids()
        if not ids:
            notify_warning(self, "Warning", "Please select a result")
            return
        if not ConfirmDialog("Publish Results",
                             f"Publish {len(ids)} result(s)? Students will see them.", self
                             ).exec() == QDialog.DialogCode.Accepted:
            return
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                result = service.publish_results_batch(ids, self._current_user_id())
                msg = f"Published: {len(result['published'])}"
                if result["errors"]:
                    msg += f"\nErrors: {len(result['errors'])}"
                notify_info(self, "Publish Results", msg)
                self.load_results()
        except Exception as e:
            notify_error(self, "Error", str(e))

    def show_history(self):
        ids = self._selected_ids()
        if not ids:
            notify_warning(self, "Warning", "Please select a result")
            return
        try:
            with get_session() as session:
                service = ResultWorkflowService(session)
                logs = service.get_result_history(ids[0])
                lines = [f"{l.timestamp}: {l.action} by user {l.user_id} -> {l.new_value or ''} {l.reason or ''}"
                         for l in logs]
                notify_info(self, "Result History", "\n".join(lines) or "No history")
        except Exception as e:
            notify_error(self, "Error", str(e))
