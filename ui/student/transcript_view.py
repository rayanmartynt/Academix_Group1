"""Student-facing transcript view - generate/download PDF transcripts."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFileDialog
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton
from ui.shared.components.tables import DataTable
from config.database import get_session
from config.settings import ensure_directories
from services.transcripts.transcript_service import TranscriptService
from database.models.student import Student
import os
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class StudentTranscriptWidget(QWidget):
    """Lets a student view transcript history and generate a new PDF."""

    def __init__(self, user_id: int, parent=None):
        super().__init__(parent)
        self.user_id = user_id
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("My Transcript")
        title.setProperty("title", True)
        layout.addWidget(title)

        btn_layout = QHBoxLayout()
        gen_btn = PrimaryButton("Generate Transcript (PDF)")
        gen_btn.clicked.connect(self.generate)
        btn_layout.addWidget(gen_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.table = DataTable()
        self.table.set_columns(["Reference", "Type", "Generated", "File"])
        layout.addWidget(self.table)
        self.load()

    def _student_id(self, session):
        return session.query(Student.student_id).filter(
            Student.user_id == self.user_id).scalar()

    def load(self):
        try:
            with get_session() as session:
                sid = self._student_id(session)
                if not sid:
                    self.table.set_data([])
                    return
                svc = TranscriptService(session)
                txs = svc.get_student_transcripts(sid)
                data = [{
                    "Reference": t.reference_number or "-",
                    "Type": t.type,
                    "Generated": t.generated_at.strftime("%Y-%m-%d %H:%M") if t.generated_at else "-",
                    "File": t.file_path or "-",
                } for t in txs]
                self.table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading transcripts: {e}")

    def generate(self):
        try:
            ensure_directories()
            path, _ = QFileDialog.getSaveFileName(
                self, "Save Transcript", "transcript.pdf", "PDF Files (*.pdf)")
            if not path:
                return
            with get_session() as session:
                sid = self._student_id(session)
                if not sid:
                    notify_warning(self, "Error", "No student record found")
                    return
                svc = TranscriptService(session)
                svc.generate_transcript(sid, path, requested_by=self.user_id)
            notify_info(self, "Success", f"Transcript saved to {path}")
            self.load()
        except Exception as e:
            notify_error(self, "Error", str(e))
