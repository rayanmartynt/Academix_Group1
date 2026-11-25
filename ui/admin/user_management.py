"""
Admin User Management UI - create, edit, activate/deactivate user accounts.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QLineEdit, QDialog, QFormLayout, QCheckBox
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.authentication.password_service import PasswordService
from database.models.user import User
from database.models.student import Student
from database.models.lecturer import Lecturer
from database.models.examination_officer import ExaminationOfficer
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)

VALID_ROLES = ["Administrator", "ExaminationOfficer", "Lecturer", "Student"]


class UserManagementWidget(QWidget):
    """Administrator user/account management screen."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.users = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("User Management")
        title.setProperty("title", True)
        layout.addWidget(title)

        # Filters
        filter_layout = QHBoxLayout()
        self.role_filter = QComboBox()
        self.role_filter.addItems(["All Roles"] + VALID_ROLES)
        self.role_filter.currentTextChanged.connect(self.load_users)
        filter_layout.addWidget(QLabel("Role:"))
        filter_layout.addWidget(self.role_filter)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search username, email, name...")
        self.search_input.textChanged.connect(self.load_users)
        filter_layout.addWidget(self.search_input)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Toolbar
        toolbar = QHBoxLayout()
        add_btn = PrimaryButton("Add User")
        add_btn.clicked.connect(self.add_user)
        toolbar.addWidget(add_btn)

        toggle_btn = SecondaryButton("Activate / Deactivate")
        toggle_btn.clicked.connect(self.toggle_active)
        toolbar.addWidget(toggle_btn)

        reset_btn = SecondaryButton("Reset Password")
        reset_btn.clicked.connect(self.reset_password)
        toolbar.addWidget(reset_btn)

        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_users)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()

        self.count_label = QLabel("0 users")
        toolbar.addWidget(self.count_label)
        layout.addLayout(toolbar)

        # Table
        self.table = DataTable()
        self.table.set_columns([
            "ID", "Username", "Email", "Role", "Profile", "Status", "Last Login"
        ])
        layout.addWidget(self.table)
        self.load_users()

    # ---------- data ----------
    def load_users(self):
        try:
            with get_session() as session:
                query = session.query(User)
                role = self.role_filter.currentText()
                if role != "All Roles":
                    query = query.filter(User.role == role)
                users = query.order_by(User.user_id).all()

                term = self.search_input.text().strip().lower()
                if term:
                    users = [u for u in users
                             if term in u.username.lower()
                             or term in u.email.lower()
                             or term in (u.role or "").lower()]

                # Snapshot to plain dicts - ORM objects detach when session closes
                self.users = [{
                    "user_id": u.user_id, "username": u.username, "email": u.email,
                    "role": u.role, "is_active": u.is_active,
                } for u in users]
                self.display_users(self.users)
        except Exception as e:
            logger.error(f"Error loading users: {e}")
            notify_error(self, "Error", f"Failed to load users: {e}")

    def _profile_label(self, session, user):
        uid = user["user_id"] if isinstance(user, dict) else user.user_id
        role = user["role"] if isinstance(user, dict) else user.role
        if role == "Student":
            s = session.query(Student).filter(Student.user_id == uid).first()
            return f"{s.student_number}" if s else "-"
        if role == "Lecturer":
            l = session.query(Lecturer).filter(Lecturer.user_id == uid).first()
            return f"{l.staff_number}" if l else "-"
        if role == "ExaminationOfficer":
            o = session.query(ExaminationOfficer).filter(
                ExaminationOfficer.user_id == uid).first()
            return f"{o.staff_number}" if o else "-"
        return "-"

    def display_users(self, users):
        data = []
        with get_session() as session:
            for u in users:
                data.append({
                    "ID": u["user_id"] if isinstance(u, dict) else u.user_id,
                    "Username": u["username"] if isinstance(u, dict) else u.username,
                    "Email": u["email"] if isinstance(u, dict) else u.email,
                    "Role": u["role"] if isinstance(u, dict) else u.role,
                    "Profile": self._profile_label(session, u),
                    "Status": "Active" if (u["is_active"] if isinstance(u, dict) else u.is_active) else "Inactive",
                    "Last Login": "-",
                })
        self.table.set_data(data)
        self.count_label.setText(f"{len(users)} users")

    def _selected_user(self):
        data = self.table.get_selected_row_data()
        if not data:
            return None
        uid = data.get("ID")
        return next((u for u in self.users if u["user_id"] == uid), None)

    # ---------- actions ----------
    def add_user(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Add User")
        dialog.setModal(True)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        cols = QHBoxLayout()
        cols.setSpacing(24)

        form = QFormLayout()
        username = QLineEdit(); username.setPlaceholderText("e.g. jdoe")
        email = QLineEdit(); email.setPlaceholderText("e.g. jdoe@uni.edu")
        password = QLineEdit(); password.setEchoMode(QLineEdit.EchoMode.Password)
        role = QComboBox(); role.addItems(VALID_ROLES)
        form.addRow("Username:", username)
        form.addRow("Email:", email)
        form.addRow("Password:", password)
        form.addRow("Role:", role)
        cols.addLayout(form)

        # Role-specific fields - always visible, validated per role on save
        extra = QFormLayout()
        first_name = QLineEdit()
        last_name = QLineEdit()
        number_field = QLineEdit()
        number_label = QLabel("Student/Staff Number:")
        extra.addRow("First Name:", first_name)
        extra.addRow("Last Name:", last_name)
        extra.addRow(number_label, number_field)

        prog_combo = QComboBox()
        level_combo = QComboBox()
        extra.addRow("Programme:", prog_combo)
        extra.addRow("Level:", level_combo)
        cols.addLayout(extra)

        with get_session() as s:
            for p in s.query(Programme).all():
                prog_combo.addItem(p.name, p.programme_id)
            for lv in s.query(AcademicLevel).all():
                level_combo.addItem(lv.name, lv.level_id)

        layout.addLayout(cols)

        def update_fields(idx):
            r = role.currentText()
            number_label.setText("Student Number:" if r == "Student" else "Staff Number:")

        role.currentIndexChanged.connect(update_fields)

        btns = QHBoxLayout()
        save_btn = PrimaryButton("Create Account")
        cancel_btn = SecondaryButton("Cancel")
        btns.addWidget(save_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)
        cancel_btn.clicked.connect(dialog.reject)

        def do_save():
            u, e, p, r = username.text().strip(), email.text().strip(), password.text(), role.currentText()
            if not u or not e or not p:
                notify_warning(dialog, "Missing", "Username, email and password are required")
                return
            pwd = PasswordService()
            ok, err = pwd.is_strong_password(p)
            if not ok:
                notify_warning(dialog, "Weak Password", err)
                return
            try:
                with get_session() as session:
                    if session.query(User).filter(User.username == u).first():
                        raise ValueError(f"Username '{u}' already exists")
                    if session.query(User).filter(User.email == e).first():
                        raise ValueError(f"Email '{e}' already exists")

                    user = User(username=u, email=e,
                                password_hash=pwd.hash_password(p),
                                role=r, is_active=True)
                    session.add(user)
                    session.flush()

                    if r == "Student":
                        if not first_name.text() or not last_name.text() or not number_field.text():
                            raise ValueError("Student requires first name, last name and student number")
                        session.add(Student(
                            user_id=user.user_id,
                            student_number=number_field.text().strip(),
                            first_name=first_name.text().strip(),
                            last_name=last_name.text().strip(),
                            programme_id=prog_combo.currentData(),
                            level_id=level_combo.currentData(),
                        ))
                    elif r == "Lecturer":
                        if not first_name.text() or not last_name.text() or not number_field.text():
                            raise ValueError("Lecturer requires first name, last name and staff number")
                        session.add(Lecturer(
                            user_id=user.user_id, staff_number=number_field.text().strip(),
                            first_name=first_name.text().strip(),
                            last_name=last_name.text().strip(),
                        ))
                    elif r == "ExaminationOfficer":
                        if not first_name.text() or not last_name.text() or not number_field.text():
                            raise ValueError("Officer requires first name, last name and staff number")
                        session.add(ExaminationOfficer(
                            user_id=user.user_id, staff_number=number_field.text().strip(),
                            first_name=first_name.text().strip(),
                            last_name=last_name.text().strip(),
                        ))
                    session.commit()
                notify_info(self, "Success", f"Account '{u}' created")
                dialog.accept()
                self.load_users()
            except Exception as ex:
                notify_error(self, "Error", str(ex))

        save_btn.clicked.connect(do_save)
        dialog.exec()

    def toggle_active(self):
        user = self._selected_user()
        if not user:
            notify_warning(self, "Warning", "Select a user first")
            return
        action = "deactivate" if user["is_active"] else "activate"
        if not ConfirmDialog("Confirm", f"{action.capitalize()} user '{user['username']}'?", self
                             ).exec() == QDialog.DialogCode.Accepted:
            return
        try:
            with get_session() as session:
                u = session.query(User).filter(User.user_id == user["user_id"]).first()
                u.is_active = not u.is_active
                session.commit()
            self.load_users()
        except Exception as e:
            notify_error(self, "Error", str(e))

    def reset_password(self):
        user = self._selected_user()
        if not user:
            notify_warning(self, "Warning", "Select a user first")
            return
        dialog = FormDialog("Reset Password", {"password": "New password"}, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        new_pw = dialog.result_data.get("password", "")
        pwd = PasswordService()
        ok, err = pwd.is_strong_password(new_pw)
        if not ok:
            notify_warning(self, "Weak Password", err)
            return
        try:
            with get_session() as session:
                u = session.query(User).filter(User.user_id == user["user_id"]).first()
                u.password_hash = pwd.hash_password(new_pw)
                session.commit()
            notify_info(self, "Success", f"Password reset for '{user['username']}'")
        except Exception as e:
            notify_error(self, "Error", str(e))
