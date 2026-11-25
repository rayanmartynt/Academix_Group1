"""
System Settings UI - institution profile, academic calendar, system settings, backups.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget,
    QLineEdit, QFormLayout, QFileDialog
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton
from ui.shared.components.dialogs import ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from config.settings import DATABASE_URL
from database.models.institution import Institution
from database.models.system_setting import SystemSetting
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.backup_record import BackupRecord
from services.backup.backup_service import BackupService
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class SettingsWidget(QWidget):
    """System settings and administration screen."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("System Settings")
        title.setProperty("title", True)
        layout.addWidget(title)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.create_institution_tab()
        self.create_calendar_tab()
        self.create_system_tab()
        self.create_backup_tab()

    # ---------- Institution ----------
    def create_institution_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("Institution Profile")
        title.setProperty("heading", True)
        layout.addWidget(title)

        self.inst_form = QFormLayout()
        self.inst_name = QLineEdit()
        self.inst_code = QLineEdit()
        self.inst_address = QLineEdit()
        self.inst_phone = QLineEdit()
        self.inst_email = QLineEdit()
        self.inst_form.addRow("Name:", self.inst_name)
        self.inst_form.addRow("Code:", self.inst_code)
        self.inst_form.addRow("Address:", self.inst_address)
        self.inst_form.addRow("Phone:", self.inst_phone)
        self.inst_form.addRow("Email:", self.inst_email)
        layout.addLayout(self.inst_form)

        btn_layout = QHBoxLayout()
        save_btn = PrimaryButton("Save Institution")
        save_btn.clicked.connect(self.save_institution)
        btn_layout.addWidget(save_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        layout.addStretch()

        self.tabs.addTab(tab, "Institution")
        self.load_institution()

    def load_institution(self):
        try:
            with get_session() as session:
                inst = session.query(Institution).first()
                if inst:
                    self.inst_name.setText(inst.name or "")
                    self.inst_code.setText(inst.code or "")
                    self.inst_address.setText(inst.address or "")
                    self.inst_phone.setText(inst.phone or "")
                    self.inst_email.setText(inst.email or "")
        except Exception as e:
            logger.error(f"Error loading institution: {e}")

    def save_institution(self):
        try:
            with get_session() as session:
                inst = session.query(Institution).first()
                if not inst:
                    notify_warning(self, "Warning", "No institution record found")
                    return
                inst.name = self.inst_name.text().strip()
                inst.code = self.inst_code.text().strip()
                inst.address = self.inst_address.text().strip()
                inst.phone = self.inst_phone.text().strip()
                inst.email = self.inst_email.text().strip()
                session.commit()
            notify_info(self, "Success", "Institution profile saved")
        except Exception as e:
            notify_error(self, "Error", str(e))

    # ---------- Academic Calendar ----------
    def create_calendar_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("Current Academic Session & Semester")
        title.setProperty("heading", True)
        layout.addWidget(title)

        info = QLabel("Set which session and semester are currently active. "
                      "Results and registrations use these values.")
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(info)

        form = QFormLayout()
        self.session_combo = self._make_table_combo(AcademicSession)
        self.semester_combo = self._make_table_combo(Semester)
        form.addRow("Current Session:", self.session_combo)
        form.addRow("Current Semester:", self.semester_combo)
        layout.addLayout(form)

        btn_layout = QHBoxLayout()
        save_btn = PrimaryButton("Set Current")
        save_btn.clicked.connect(self.save_calendar)
        btn_layout.addWidget(save_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Lists of all sessions/semesters
        layout.addWidget(QLabel("All Sessions:"))
        self.session_table = DataTable()
        self.session_table.set_columns(["ID", "Name", "Start", "End", "Current"])
        layout.addWidget(self.session_table)

        layout.addWidget(QLabel("All Semesters:"))
        self.semester_table = DataTable()
        self.semester_table.set_columns(["ID", "Name", "Number", "Session", "Current"])
        layout.addWidget(self.semester_table)

        self.tabs.addTab(tab, "Academic Calendar")
        self.load_calendar()

    def _make_table_combo(self, model):
        from PyQt6.QtWidgets import QComboBox
        combo = QComboBox()
        combo.setMaximumWidth(400)
        return combo

    def load_calendar(self):
        try:
            with get_session() as session:
                sessions = session.query(AcademicSession).order_by(AcademicSession.session_id).all()
                semesters = session.query(Semester).order_by(Semester.semester_id).all()

                self.session_combo.clear()
                self.semester_combo.clear()
                for s in sessions:
                    label = f"{s.name} {'(current)' if s.is_current else ''}"
                    self.session_combo.addItem(label, s.session_id)
                    if s.is_current:
                        self.session_combo.setCurrentIndex(self.session_combo.count() - 1)
                for s in semesters:
                    label = f"{s.name}{' - Session ' + str(s.session_id) if s.session_id else ''} {'(current)' if s.is_current else ''}"
                    self.semester_combo.addItem(label, s.semester_id)
                    if s.is_current:
                        self.semester_combo.setCurrentIndex(self.semester_combo.count() - 1)

                sess_names = {s.session_id: s.name for s in sessions}
                self.session_table.set_data([{
                    "ID": s.session_id, "Name": s.name,
                    "Start": str(s.start_date) if s.start_date else "-",
                    "End": str(s.end_date) if s.end_date else "-",
                    "Current": "Yes" if s.is_current else "No",
                } for s in sessions])
                self.semester_table.set_data([{
                    "ID": s.semester_id, "Name": s.name, "Number": s.number,
                    "Session": sess_names.get(s.session_id, "-"),
                    "Current": "Yes" if s.is_current else "No",
                } for s in semesters])
        except Exception as e:
            logger.error(f"Error loading calendar: {e}")

    def save_calendar(self):
        sid = self.session_combo.currentData()
        semid = self.semester_combo.currentData()
        if not sid or not semid:
            notify_warning(self, "Warning", "Select a session and semester")
            return
        try:
            with get_session() as session:
                session.query(AcademicSession).update({"is_current": False})
                session.query(Semester).update({"is_current": False})
                session.query(AcademicSession).filter(
                    AcademicSession.session_id == sid).update({"is_current": True})
                session.query(Semester).filter(
                    Semester.semester_id == semid).update({"is_current": True})
                session.commit()
            notify_info(self, "Success", "Current session/semester updated")
            self.load_calendar()
        except Exception as e:
            notify_error(self, "Error", str(e))

    # ---------- System settings ----------
    def create_system_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("System Configuration")
        title.setProperty("heading", True)
        layout.addWidget(title)

        self.sys_table = DataTable()
        self.sys_table.set_columns(["Key", "Value", "Description", "Updated"])
        layout.addWidget(self.sys_table)

        btn_layout = QHBoxLayout()
        add_btn = PrimaryButton("Add / Update Setting")
        add_btn.clicked.connect(self.edit_setting)
        btn_layout.addWidget(add_btn)
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_settings)
        btn_layout.addWidget(refresh_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.tabs.addTab(tab, "System Settings")
        self.load_settings()

    def load_settings(self):
        try:
            with get_session() as session:
                rows = session.query(SystemSetting).order_by(SystemSetting.key).all()
                self.sys_table.set_data([{
                    "Key": r.key, "Value": r.value or "",
                    "Description": r.description or "",
                    "Updated": r.updated_at.strftime("%Y-%m-%d") if r.updated_at else "-",
                } for r in rows])
        except Exception as e:
            logger.error(f"Error loading settings: {e}")

    def edit_setting(self):
        from ui.shared.components.dialogs import FormDialog
        from PyQt6.QtWidgets import QDialog
        dialog = FormDialog("System Setting", {
            "key": "Key (e.g., institution.name)",
            "value": "Value",
            "description": "Description",
        }, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        d = dialog.result_data
        try:
            with get_session() as session:
                row = session.query(SystemSetting).filter(
                    SystemSetting.key == d["key"]).first()
                if row:
                    row.value = d["value"]
                    row.description = d["description"]
                else:
                    session.add(SystemSetting(key=d["key"], value=d["value"],
                                              description=d["description"]))
                session.commit()
            self.load_settings()
        except Exception as e:
            notify_error(self, "Error", str(e))

    # ---------- Backups ----------
    def create_backup_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("Database Backups")
        title.setProperty("heading", True)
        layout.addWidget(title)

        info = QLabel("Create a full PostgreSQL backup. Files are stored in the "
                      "project's backups folder and recorded here.")
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(info)

        btn_layout = QHBoxLayout()
        backup_btn = PrimaryButton("Create Backup Now")
        backup_btn.clicked.connect(self.create_backup)
        btn_layout.addWidget(backup_btn)
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_backups)
        btn_layout.addWidget(refresh_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.backup_table = DataTable()
        self.backup_table.set_columns(["File", "Size", "Type", "Created", "Path"])
        layout.addWidget(self.backup_table)

        self.tabs.addTab(tab, "Backups")
        self.load_backups()

    def create_backup(self):
        try:
            with get_session() as session:
                svc = BackupService(session, DATABASE_URL)
                record = svc.create_backup()
            notify_info(self, "Backup Complete",
                                    f"Backup saved:\n{record.file_path}")
            self.load_backups()
        except Exception as e:
            notify_error(self, "Backup Failed", str(e))

    def load_backups(self):
        try:
            with get_session() as session:
                rows = session.query(BackupRecord).order_by(
                    BackupRecord.created_at.desc()).all()
                self.backup_table.set_data([{
                    "File": r.file_path.split("\\")[-1].split("/")[-1],
                    "Size": f"{(r.file_size or 0) / 1024:.0f} KB",
                    "Type": "Full",
                    "Created": r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "-",
                    "Path": r.file_path,
                } for r in rows])
        except Exception as e:
            logger.error(f"Error loading backups: {e}")
