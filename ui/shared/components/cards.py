"""
Card components for dashboard statistics.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from typing import Optional


class StatCard(QWidget):
    """Card widget for displaying statistics."""

    def __init__(self, title: str, value: str, subtitle: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.title = title
        self.value = value
        self.subtitle = subtitle
        self.init_ui()

    def init_ui(self):
        """Initialize the card UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD)
        layout.setSpacing(Theme.SPACING_SM)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Title
        title_label = QLabel(self.title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {Theme.COLOR_TEXT_LIGHT.name()};
                font-size: {Theme.FONT_SIZE_BODY}pt;
                font-weight: bold;
            }}
        """)
        layout.addWidget(title_label)

        # Value
        value_label = QLabel(self.value)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        value_label.setStyleSheet(f"""
            QLabel {{
                color: {Theme.COLOR_PRIMARY.name()};
                font-size: {Theme.FONT_SIZE_LARGE}pt;
                font-weight: bold;
            }}
        """)
        layout.addWidget(value_label)

        # Subtitle (optional)
        if self.subtitle:
            subtitle_label = QLabel(self.subtitle)
            subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            subtitle_label.setStyleSheet(f"""
                QLabel {{
                    color: {Theme.COLOR_TEXT_LIGHT.name()};
                    font-size: {Theme.FONT_SIZE_BODY}pt;
                }}
            """)
            layout.addWidget(subtitle_label)

        # Style the card
        self.setStyleSheet(f"""
            StatCard {{
                background-color: white;
                border: 1px solid #E2E8F0;
                border-radius: {Theme.BORDER_RADIUS_LG}px;
                padding: {Theme.SPACING_MD}px;
            }}
            StatCard:hover {{
                border: 2px solid {Theme.COLOR_SECONDARY.name()};
            }}
        """)

    def set_value(self, value: str):
        """Update the value displayed on the card."""
        self.value = value
        # Update the label
        for i in range(self.layout().count()):
            widget = self.layout().itemAt(i).widget()
            if isinstance(widget, QLabel) and widget.text() == self.value:
                widget.setText(value)
                break


class InfoCard(QWidget):
    """Card widget for displaying information with icon and text."""

    def __init__(self, title: str, content: str, icon: Optional[str] = None, parent=None):
        super().__init__(parent)
        self.title = title
        self.content = content
        self.icon = icon
        self.init_ui()

    def init_ui(self):
        """Initialize the card UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD)
        layout.setSpacing(Theme.SPACING_MD)

        # Icon (optional)
        if self.icon:
            icon_label = QLabel(self.icon)
            icon_label.setStyleSheet("font-size: 24pt;")
            layout.addWidget(icon_label)

        # Content layout
        content_layout = QVBoxLayout()
        content_layout.setSpacing(Theme.SPACING_XS)

        # Title
        title_label = QLabel(self.title)
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {Theme.COLOR_TEXT.name()};
                font-size: {Theme.FONT_SIZE_HEADING}pt;
                font-weight: bold;
            }}
        """)
        content_layout.addWidget(title_label)

        # Content
        content_label = QLabel(self.content)
        content_label.setWordWrap(True)
        content_label.setStyleSheet(f"""
            QLabel {{
                color: {Theme.COLOR_TEXT_LIGHT.name()};
                font-size: {Theme.FONT_SIZE_BODY}pt;
            }}
        """)
        content_layout.addWidget(content_label)

        layout.addLayout(content_layout)
        layout.addStretch()

        # Style the card
        self.setStyleSheet(f"""
            InfoCard {{
                background-color: white;
                border: 1px solid #E2E8F0;
                border-left: 4px solid {Theme.COLOR_SECONDARY.name()};
                border-radius: {Theme.BORDER_RADIUS_LG}px;
                padding: {Theme.SPACING_MD}px;
            }}
        """)


class DashboardGrid(QWidget):
    """Grid layout for dashboard cards."""

    def __init__(self, columns: int = 4, parent=None):
        super().__init__(parent)
        self.columns = columns
        self.init_ui()

    def init_ui(self):
        """Initialize the grid UI."""
        self.layout = QGridLayout(self)
        self.layout.setContentsMargins(Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD, Theme.SPACING_MD)
        self.layout.setSpacing(Theme.SPACING_MD)

    def add_card(self, card: QWidget, row: int, col: int):
        """Add a card to the grid."""
        self.layout.addWidget(card, row, col)

    def add_stat_card(self, title: str, value: str, row: int, col: int, subtitle: Optional[str] = None):
        """Add a stat card to the grid."""
        card = StatCard(title, value, subtitle)
        self.add_card(card, row, col)
