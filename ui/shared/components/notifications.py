"""
In-app toast notifications - non-modal messages shown inside the window.
"""
from PyQt6.QtWidgets import QLabel
from PyQt6.QtCore import Qt, QTimer

_COLORS = {
    "info": "#2B6CB0",
    "success": "#2F855A",
    "warning": "#B7791F",
    "error": "#C53030",
}


def _show(parent, title: str, text: str, kind: str = "info"):
    """Show a temporary toast inside the top-level window."""
    if parent is None:
        return
    win = parent.window() or parent
    message = f"{title}: {text}" if title else text

    toast = QLabel(message, win)
    color = _COLORS.get(kind, _COLORS["info"])
    toast.setStyleSheet(f"""
        QLabel {{
            background-color: {color};
            color: white;
            padding: 10px 18px;
            border-radius: 6px;
            font-weight: bold;
        }}
    """)
    toast.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    toast.adjustSize()
    margin = 20
    x = win.width() - toast.width() - margin
    y = win.height() - toast.height() - margin
    toast.move(max(margin, x), max(margin, y))
    toast.show()
    toast.raise_()
    QTimer.singleShot(4000, toast.deleteLater)


def notify_info(parent, title: str, text: str):
    """Drop-in replacement for QMessageBox.information."""
    _show(parent, title, text, "info")


def notify_success(parent, title: str, text: str):
    """Drop-in replacement for success messages."""
    _show(parent, title, text, "success")


def notify_warning(parent, title: str, text: str):
    """Drop-in replacement for QMessageBox.warning."""
    _show(parent, title, text, "warning")


def notify_error(parent, title: str, text: str):
    """Drop-in replacement for QMessageBox.critical."""
    _show(parent, title, text, "error")
