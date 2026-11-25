"""
Login dialog for user authentication.
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeyEvent
from ui.shared.styles.theme import Theme
from config.database import get_session
from services.authentication.auth_service import (
    AuthenticationService,
    InvalidCredentialsError,
    AccountInactiveError,
    AccountLockedError
)
from database.models.user import User
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class LoginDialog(QDialog):
    """
    Dialog for user login.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.authenticated_user = None
        self.authenticated_user_id = None
        self.authenticated_username = None
        self.authenticated_role = None
        self.auth_service = None
        self.init_ui()

    def init_ui(self):
        """Initialize the UI components."""
        self.setWindowTitle("Login - Academix")
        self.setFixedSize(420, 420)
        self.setModal(True)

        # Root layout with outer margin
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Header band ----
        header = QFrame()
        header.setObjectName("loginHeader")
        header.setStyleSheet(
            f"QFrame#loginHeader {{ background-color: {Theme.COLOR_PRIMARY.name()}; }}"
        )
        header.setFixedHeight(110)
        h_layout = QVBoxLayout(header)
        h_layout.setContentsMargins(24, 20, 24, 16)
        h_layout.setSpacing(2)

        app_title = QLabel("Academix")
        app_title.setStyleSheet("color: white; font-size: 22pt; font-weight: bold;")
        h_layout.addWidget(app_title)

        subtitle = QLabel("Digital Exam & Results Management System")
        subtitle.setStyleSheet("color: rgba(255,255,255,200);")
        h_layout.addWidget(subtitle)
        h_layout.addStretch()
        root.addWidget(header)

        # ---- Form body ----
        body = QFrame()
        body.setObjectName("loginBody")
        body.setStyleSheet(
            f"QFrame#loginBody {{ background-color: {Theme.COLOR_SURFACE.name()}; }}"
        )
        form = QVBoxLayout(body)
        form.setContentsMargins(32, 28, 32, 24)
        form.setSpacing(14)

        # Username field
        u_label = QLabel("Username or Email")
        u_label.setStyleSheet("font-weight: bold;")
        form.addWidget(u_label)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter your username or email")
        self.username_input.setMinimumHeight(38)
        self.username_input.setStyleSheet(
            "QLineEdit { border: 1px solid #c9d2e0; border-radius: 6px; padding: 6px 10px; }"
            "QLineEdit:focus { border: 1px solid " + Theme.COLOR_PRIMARY.name() + "; }"
        )
        form.addWidget(self.username_input)

        # Password field
        p_label = QLabel("Password")
        p_label.setStyleSheet("font-weight: bold;")
        form.addWidget(p_label)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Enter your password")
        self.password_input.setMinimumHeight(38)
        self.password_input.setStyleSheet(
            "QLineEdit { border: 1px solid #c9d2e0; border-radius: 6px; padding: 6px 10px; }"
            "QLineEdit:focus { border: 1px solid " + Theme.COLOR_PRIMARY.name() + "; }"
        )
        form.addWidget(self.password_input)

        form.addSpacing(6)

        # Login button
        self.login_button = QPushButton("Sign In")
        self.login_button.setMinimumHeight(42)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.setStyleSheet(
            f"QPushButton {{ background-color: {Theme.COLOR_PRIMARY.name()}; color: white; "
            "border: none; border-radius: 6px; font-size: 11pt; font-weight: bold; }"
            f"QPushButton:hover {{ background-color: {Theme.COLOR_SECONDARY.name()}; }}"
            "QPushButton:disabled { background-color: #9aa7b8; }"
        )
        self.login_button.clicked.connect(self.handle_login)
        form.addWidget(self.login_button)

        # Info label
        info_label = QLabel("Contact your administrator if you cannot sign in.")
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info_label.setStyleSheet("color: #7a8699; font-size: 9pt;")
        form.addWidget(info_label)

        form.addStretch()
        root.addWidget(body)

        self.username_input.setFocus()

    def keyPressEvent(self, event: QKeyEvent):
        """Handle key press events."""
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            self.handle_login()
        else:
            super().keyPressEvent(event)

    def handle_login(self):
        """Handle login button click."""
        username = self.username_input.text().strip()
        password = self.password_input.text()

        if not username or not password:
            notify_warning(self, "Login Error", "Please enter both username and password.")
            return

        # Disable button during authentication
        self.login_button.setEnabled(False)
        self.login_button.setText("Signing in...")

        try:
            # Initialize auth service with database session
            with get_session() as session:
                self.auth_service = AuthenticationService(session)

                # Attempt login
                user = self.auth_service.login(username, password)
                self.authenticated_user = user
                self.authenticated_user_id = user.user_id
                self.authenticated_username = user.username
                self.authenticated_role = user.role

                # Success
                notify_info(self, "Login Successful", f"Welcome, {user.username}!")
                self.accept()

        except InvalidCredentialsError as e:
            notify_error(self, "Login Failed", str(e))
            self.password_input.clear()
            self.password_input.setFocus()

        except AccountInactiveError as e:
            notify_error(self, "Account Inactive", str(e))

        except AccountLockedError as e:
            notify_error(self, "Account Locked", str(e))

        except Exception as e:
            logger.error(f"Unexpected error during login: {e}")
            notify_error(self, "Login Error", "An unexpected error occurred. Please try again.")

        finally:
            # Re-enable button
            self.login_button.setEnabled(True)
            self.login_button.setText("Sign In")
