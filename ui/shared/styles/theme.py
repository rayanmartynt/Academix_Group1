"""
Theme and styling configuration for Academix UI.
"""
from PyQt6.QtGui import QColor, QPalette, QFont
from PyQt6.QtCore import Qt


class Theme:
    """
    Color palette and styling constants for Academix.
    """

    # Colors
    COLOR_PRIMARY = QColor(26, 54, 93)  # Deep Navy (#1A365D)
    COLOR_SECONDARY = QColor(66, 153, 225)  # Royal Blue (#4299E1)
    COLOR_BACKGROUND = QColor(255, 255, 255)  # White
    COLOR_SURFACE = QColor(247, 250, 252)  # Light Grey (#F7FAFC)
    COLOR_TEXT = QColor(45, 55, 72)  # Dark Grey (#2D3748)
    COLOR_TEXT_LIGHT = QColor(113, 128, 150)  # Light Grey (#718096)
    COLOR_ACCENT = QColor(72, 187, 120)  # Subtle Green (#48BB78)

    # Status Colors
    COLOR_PENDING = QColor(160, 174, 192)  # Grey (#A0AEC0)
    COLOR_SUBMITTED = QColor(66, 153, 225)  # Blue (#4299E1)
    COLOR_UNDER_REVIEW = QColor(159, 122, 234)  # Purple (#9F7AEA)
    COLOR_REJECTED = QColor(245, 101, 101)  # Red (#F56565)
    COLOR_APPROVED = QColor(72, 187, 120)  # Green (#48BB78)
    COLOR_PUBLISHED = QColor(47, 133, 90)  # Dark Green (#2F855A)
    COLOR_GNS = QColor(237, 137, 54)  # Orange (#ED8936)
    COLOR_DNA = QColor(245, 101, 101)  # Red (#F56565)
    COLOR_DNS = QColor(159, 122, 234)  # Purple (#9F7AEA)

    # Spacing
    SPACING_XS = 4
    SPACING_SM = 8
    SPACING_MD = 16
    SPACING_LG = 24
    SPACING_XL = 32

    # Border Radius
    BORDER_RADIUS_SM = 4
    BORDER_RADIUS_MD = 8
    BORDER_RADIUS_LG = 12

    # Fonts
    FONT_FAMILY = "Segoe UI, Roboto, Helvetica, Arial, sans-serif"
    FONT_SIZE_BODY = 11
    FONT_SIZE_HEADING = 14
    FONT_SIZE_TITLE = 18
    FONT_SIZE_LARGE = 24

    @staticmethod
    def get_stylesheet() -> str:
        """
        Get the main application stylesheet.
        """
        return f"""
        QMainWindow {{
            background-color: {Theme.COLOR_SURFACE.name()};
        }}

        QWidget {{
            font-family: {Theme.FONT_FAMILY};
            font-size: {Theme.FONT_SIZE_BODY}pt;
            color: {Theme.COLOR_TEXT.name()};
        }}

        QMenuBar {{
            background-color: {Theme.COLOR_PRIMARY.name()};
            color: white;
            padding: {Theme.SPACING_SM}px;
        }}

        QMenuBar::item {{
            padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
            border-radius: {Theme.BORDER_RADIUS_SM}px;
        }}

        QMenuBar::item:selected {{
            background-color: {Theme.COLOR_SECONDARY.name()};
        }}

        QToolBar {{
            background-color: {Theme.COLOR_PRIMARY.name()};
            color: white;
            spacing: {Theme.SPACING_SM}px;
            padding: {Theme.SPACING_SM}px;
        }}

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

        QPushButton[secondary="true"] {{
            background-color: {Theme.COLOR_SURFACE.name()};
            color: {Theme.COLOR_TEXT.name()};
            border: 1px solid {Theme.COLOR_TEXT_LIGHT.name()};
        }}

        QPushButton[secondary="true"]:hover {{
            background-color: {Theme.COLOR_PENDING.lighter(110).name()};
        }}

        QPushButton[danger="true"] {{
            background-color: {Theme.COLOR_REJECTED.name()};
        }}

        QPushButton[danger="true"]:hover {{
            background-color: {Theme.COLOR_REJECTED.darker(110).name()};
        }}

        QPushButton[success="true"] {{
            background-color: {Theme.COLOR_APPROVED.name()};
        }}

        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {{
            border: 1px solid #CBD5E0;
            border-radius: {Theme.BORDER_RADIUS_SM}px;
            padding: 6px 10px;
            background-color: white;
            min-height: 20px;
            selection-background-color: {Theme.COLOR_SECONDARY.name()};
        }}

        QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover, QComboBox:hover,
        QSpinBox:hover, QDoubleSpinBox:hover, QDateEdit:hover {{
            border: 1px solid {Theme.COLOR_SECONDARY.name()};
        }}

        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus,
        QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {{
            border: 2px solid {Theme.COLOR_SECONDARY.name()};
            padding: 5px 9px;
        }}

        QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled {{
            background-color: {Theme.COLOR_SURFACE.name()};
            color: {Theme.COLOR_TEXT_LIGHT.name()};
        }}

        QComboBox::drop-down {{
            border: none;
            width: 24px;
        }}

        QComboBox::down-arrow {{
            image: none;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 5px solid {Theme.COLOR_TEXT_LIGHT.name()};
            margin-right: 8px;
        }}

        QComboBox QAbstractItemView {{
            border: 1px solid #CBD5E0;
            border-radius: {Theme.BORDER_RADIUS_SM}px;
            background-color: white;
            selection-background-color: {Theme.COLOR_SECONDARY.name()};
            selection-color: white;
            padding: 4px;
            outline: none;
        }}

        QDialog, QFormDialog {{
            background-color: white;
        }}

        QLabel {{
            color: {Theme.COLOR_TEXT.name()};
        }}

        QLabel[heading="true"] {{
            font-size: {Theme.FONT_SIZE_HEADING}pt;
            font-weight: bold;
            color: {Theme.COLOR_PRIMARY.name()};
        }}

        QLabel[title="true"] {{
            font-size: {Theme.FONT_SIZE_TITLE}pt;
            font-weight: bold;
            color: {Theme.COLOR_PRIMARY.name()};
        }}

        QTableWidget {{
            border: 1px solid {Theme.COLOR_TEXT_LIGHT.name()};
            border-radius: {Theme.BORDER_RADIUS_SM}px;
            background-color: white;
            gridline-color: {Theme.COLOR_SURFACE.name()};
        }}

        QTableWidget::item {{
            padding: {Theme.SPACING_SM}px;
        }}

        QTableWidget::item:selected {{
            background-color: {Theme.COLOR_SECONDARY.name()};
            color: white;
        }}

        QHeaderView::section {{
            background-color: {Theme.COLOR_SURFACE.name()};
            color: {Theme.COLOR_TEXT.name()};
            padding: {Theme.SPACING_SM}px;
            border: none;
            border-bottom: 2px solid {Theme.COLOR_TEXT_LIGHT.name()};
            font-weight: bold;
        }}

        QScrollBar:vertical {{
            border: none;
            background-color: {Theme.COLOR_SURFACE.name()};
            width: 12px;
            border-radius: {Theme.BORDER_RADIUS_SM}px;
        }}

        QScrollBar::handle:vertical {{
            background-color: {Theme.COLOR_TEXT_LIGHT.name()};
            border-radius: {Theme.BORDER_RADIUS_SM}px;
            min-height: 20px;
        }}

        QScrollBar::handle:vertical:hover {{
            background-color: {Theme.COLOR_TEXT.name()};
        }}

        QTabWidget::pane {{
            border: 1px solid {Theme.COLOR_TEXT_LIGHT.name()};
            border-radius: {Theme.BORDER_RADIUS_SM}px;
            background-color: white;
        }}

        QTabBar::tab {{
            background-color: {Theme.COLOR_SURFACE.name()};
            color: {Theme.COLOR_TEXT.name()};
            padding: {Theme.SPACING_SM}px {Theme.SPACING_MD}px;
            border-top-left-radius: {Theme.BORDER_RADIUS_SM}px;
            border-top-right-radius: {Theme.BORDER_RADIUS_SM}px;
            margin-right: 2px;
        }}

        QTabBar::tab:selected {{
            background-color: white;
            color: {Theme.COLOR_PRIMARY.name()};
            border-bottom: 2px solid {Theme.COLOR_PRIMARY.name()};
        }}

        QGroupBox {{
            border: 1px solid {Theme.COLOR_TEXT_LIGHT.name()};
            border-radius: {Theme.BORDER_RADIUS_SM}px;
            margin-top: {Theme.SPACING_MD}px;
            padding-top: {Theme.SPACING_SM}px;
            font-weight: bold;
            color: {Theme.COLOR_PRIMARY.name()};
        }}

        QGroupBox::title {{
            subcontrol-origin: margin;
            left: {Theme.SPACING_MD}px;
            padding: 0 {Theme.SPACING_SM}px;
        }}
        """

    @staticmethod
    def apply_theme(app):
        """
        Apply the theme to the application.
        """
        app.setStyleSheet(Theme.get_stylesheet())
