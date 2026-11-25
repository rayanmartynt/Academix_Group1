"""
Main application window for Academix.
"""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QLabel, QPushButton
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon
from typing import Optional
from ui.shared.styles.theme import Theme
from config.settings import APP_TITLE, WINDOW_WIDTH, WINDOW_HEIGHT


class MainWindow(QMainWindow):
    """
    Main application window with sidebar navigation and content area.
    """

    # Signals
    logout_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.current_user = None
        self.init_ui()

    def init_ui(self):
        """Initialize the UI components."""
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Create sidebar
        self.sidebar = self.create_sidebar()
        main_layout.addWidget(self.sidebar)

        # Create content area
        self.content_area = QStackedWidget()
        main_layout.addWidget(self.content_area, stretch=1)

        # Apply theme
        Theme.apply_theme(self)

    def create_sidebar(self) -> QWidget:
        """Create the sidebar navigation."""
        sidebar = QWidget()
        sidebar.setFixedWidth(240)
        sidebar.setStyleSheet(f"""
            QWidget {{
                background-color: {Theme.COLOR_PRIMARY.name()};
            }}
        """)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # App title/logo area
        title_widget = QWidget()
        title_layout = QVBoxLayout(title_widget)
        title_layout.setContentsMargins(Theme.SPACING_MD, Theme.SPACING_LG, Theme.SPACING_MD, Theme.SPACING_MD)

        app_label = QLabel("Academix")
        app_label.setStyleSheet(f"""
            QLabel {{
                color: white;
                font-size: {Theme.FONT_SIZE_LARGE}pt;
                font-weight: bold;
            }}
        """)
        app_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(app_label)

        subtitle_label = QLabel("Digital Exam & Results Management")
        subtitle_label.setStyleSheet(f"""
            QLabel {{
                color: {Theme.COLOR_SECONDARY.name()};
                font-size: {Theme.FONT_SIZE_BODY}pt;
            }}
        """)
        subtitle_label.setWordWrap(True)
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(subtitle_label)

        layout.addWidget(title_widget)

        # Navigation buttons container
        self.nav_container = QWidget()
        nav_layout = QVBoxLayout(self.nav_container)
        nav_layout.setContentsMargins(Theme.SPACING_SM, Theme.SPACING_MD, Theme.SPACING_SM, Theme.SPACING_MD)
        nav_layout.setSpacing(Theme.SPACING_SM)

        layout.addWidget(self.nav_container, stretch=1)

        # User info area
        self.user_info_widget = QWidget()
        user_info_layout = QVBoxLayout(self.user_info_widget)
        user_info_layout.setContentsMargins(Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD)

        self.user_label = QLabel("Not logged in")
        self.user_label.setStyleSheet("color: white;")
        user_info_layout.addWidget(self.user_label)

        logout_btn = QPushButton("Logout")
        logout_btn.setStyleSheet(f"""
            QPushButton {{
                text-align: center;
                padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
                background-color: transparent;
                color: white;
                border: 1px solid rgba(255, 255, 255, 80);
                border-radius: {Theme.BORDER_RADIUS_SM}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Theme.COLOR_REJECTED.name()};
                border: none;
            }}
        """)
        logout_btn.clicked.connect(self.logout_requested.emit)
        user_info_layout.addWidget(logout_btn)

        layout.addWidget(self.user_info_widget)

        return sidebar

    def add_navigation_button(self, text: str, callback, icon: Optional[str] = None) -> QPushButton:
        """
        Add a navigation button to the sidebar.
        """
        btn = QPushButton(text)
        btn.setProperty("secondary", True)
        btn.setStyleSheet(f"""
            QPushButton {{
                text-align: left;
                padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
                background-color: transparent;
                color: white;
                border: none;
                border-radius: {Theme.BORDER_RADIUS_SM}px;
            }}
            QPushButton:hover {{
                background-color: {Theme.COLOR_SECONDARY.name()};
            }}
            QPushButton:checked {{
                background-color: {Theme.COLOR_SECONDARY.name()};
                font-weight: bold;
            }}
        """)
        btn.setCheckable(True)

        def _on_click(checked=False, b=btn, cb=callback):
            for i in range(self.nav_container.layout().count()):
                other = self.nav_container.layout().itemAt(i).widget()
                if other is not b and isinstance(other, QPushButton):
                    other.setChecked(False)
            b.setChecked(True)
            cb()

        btn.clicked.connect(_on_click)

        self.nav_container.layout().addWidget(btn)
        return btn

    def set_current_user(self, user):
        """
        Set the current logged-in user.
        Accepts a SimpleNamespace/dict-like with username and role,
        or None.
        """
        self.current_user = user
        if user:
            username = getattr(user, "username", None) or (user.get("username") if isinstance(user, dict) else "User")
            role = getattr(user, "role", None) or (user.get("role") if isinstance(user, dict) else "")
            self.user_label.setText(f"{username}\n({role})")
        else:
            self.user_label.setText("Not logged in")

    def set_content_widget(self, widget: QWidget):
        """
        Set the current content widget.
        """
        # Remove existing widgets
        while self.content_area.count() > 0:
            old_widget = self.content_area.widget(0)
            self.content_area.removeWidget(old_widget)
            old_widget.deleteLater()

        # Add new widget
        self.content_area.addWidget(widget)
        self.content_area.setCurrentWidget(widget)

    def show_login(self):
        """Show the login screen."""
        from ui.authentication.login_dialog import LoginDialog
        login_dialog = LoginDialog(self)
        if login_dialog.exec() == LoginDialog.DialogCode.Accepted:
            from types import SimpleNamespace
            user_info = SimpleNamespace(
                user_id=login_dialog.authenticated_user_id,
                username=login_dialog.authenticated_username,
                role=login_dialog.authenticated_role,
            )
            self.set_current_user(user_info)
            return user_info
        return None

    def closeEvent(self, event):
        """Handle window close event."""
        # Clean up resources
        super().closeEvent(event)
