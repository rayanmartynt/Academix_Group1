"""
Custom button components with different styles.
"""
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from ui.shared.styles.theme import Theme


class PrimaryButton(QPushButton):
    """Primary action button (navy background)."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("primary", True)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.COLOR_PRIMARY.name()};
                color: white;
                border: none;
                padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
                border-radius: {Theme.BORDER_RADIUS_SM}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Theme.COLOR_SECONDARY.name()};
            }}
            QPushButton:pressed {{
                background-color: {Theme.COLOR_PRIMARY.darker(110).name()};
            }}
            QPushButton:disabled {{
                background-color: {Theme.COLOR_PENDING.name()};
                color: {Theme.COLOR_TEXT_LIGHT.name()};
            }}
        """)


class SecondaryButton(QPushButton):
    """Secondary action button (grey background)."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("secondary", True)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.COLOR_SURFACE.name()};
                color: {Theme.COLOR_TEXT.name()};
                border: 1px solid {Theme.COLOR_TEXT_LIGHT.name()};
                padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
                border-radius: {Theme.BORDER_RADIUS_SM}px;
            }}
            QPushButton:hover {{
                background-color: {Theme.COLOR_PENDING.lighter(110).name()};
            }}
            QPushButton:pressed {{
                background-color: {Theme.COLOR_PENDING.name()};
            }}
            QPushButton:disabled {{
                background-color: {Theme.COLOR_SURFACE.name()};
                color: {Theme.COLOR_TEXT_LIGHT.name()};
            }}
        """)


class DangerButton(QPushButton):
    """Danger action button (red background)."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("danger", True)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.COLOR_REJECTED.name()};
                color: white;
                border: none;
                padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
                border-radius: {Theme.BORDER_RADIUS_SM}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Theme.COLOR_REJECTED.darker(110).name()};
            }}
            QPushButton:pressed {{
                background-color: {Theme.COLOR_REJECTED.darker(120).name()};
            }}
            QPushButton:disabled {{
                background-color: {Theme.COLOR_PENDING.name()};
                color: {Theme.COLOR_TEXT_LIGHT.name()};
            }}
        """)


class SuccessButton(QPushButton):
    """Success action button (green background)."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("success", True)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {Theme.COLOR_APPROVED.name()};
                color: white;
                border: none;
                padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
                border-radius: {Theme.BORDER_RADIUS_SM}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Theme.COLOR_APPROVED.darker(110).name()};
            }}
            QPushButton:pressed {{
                background-color: {Theme.COLOR_APPROVED.darker(120).name()};
            }}
            QPushButton:disabled {{
                background-color: {Theme.COLOR_PENDING.name()};
                color: {Theme.COLOR_TEXT_LIGHT.name()};
            }}
        """)


class IconButton(QPushButton):
    """Icon-only button for compact layouts."""

    def __init__(self, icon_path: str, tooltip: str, parent=None):
        super().__init__(parent)
        self.setIcon(QIcon(icon_path))
        self.setToolTip(tooltip)
        self.setFixedSize(32, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: {Theme.BORDER_RADIUS_SM}px;
                padding: {Theme.SPACING_XS}px;
            }}
            QPushButton:hover {{
                background-color: {Theme.COLOR_PENDING.lighter(110).name()};
            }}
        """)
