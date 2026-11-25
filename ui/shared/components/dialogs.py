"""
Custom dialog components.
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFormLayout, QLineEdit, QDialogButtonBox
)
from PyQt6.QtCore import Qt
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from typing import Optional, Dict, Any


class BaseDialog(QDialog):
    """Base dialog with standard styling and layout."""

    def __init__(self, title: str, parent=None, modal: bool = True):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(modal)
        self.result_data = {}

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(Theme.SPACING_XL, Theme.SPACING_XL, Theme.SPACING_XL, Theme.SPACING_XL)
        self.layout.setSpacing(Theme.SPACING_LG)

        # Title
        self.title_label = QLabel(title)
        self.title_label.setProperty("title", True)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.title_label)

    def add_widget(self, widget):
        """Add a widget to the dialog layout."""
        self.layout.addWidget(widget)

    def add_layout(self, layout):
        """Add a layout to the dialog layout."""
        self.layout.addLayout(layout)

    def add_buttons(self, buttons: list):
        """Add buttons to the dialog."""
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        for button in buttons:
            button_layout.addWidget(button)
        button_layout.addStretch()
        self.layout.addLayout(button_layout)

    def set_result(self, key: str, value: Any):
        """Set a result value."""
        self.result_data[key] = value

    def get_result(self, key: str) -> Any:
        """Get a result value."""
        return self.result_data.get(key)

    def accept(self, **kwargs):
        """Accept the dialog with result data."""
        self.result_data.update(kwargs)
        super().accept()

    def reject(self):
        """Reject the dialog."""
        self.result_data.clear()
        super().reject()


class ConfirmDialog(BaseDialog):
    """Confirmation dialog for destructive actions."""

    def __init__(self, title: str, message: str, parent=None):
        super().__init__(title, parent)

        # Message
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        self.add_widget(message_label)

        # Buttons
        yes_button = DangerButton("Yes, I'm sure")
        yes_button.clicked.connect(self.accept)

        no_button = SecondaryButton("Cancel")
        no_button.clicked.connect(self.reject)

        self.add_buttons([no_button, yes_button])


class InputDialog(BaseDialog):
    """Dialog for single text input."""

    def __init__(self, title: str, label: str, parent=None, default_value: str = ""):
        super().__init__(title, parent)

        # Input field
        self.input_field = QLineEdit()
        self.input_field.setText(default_value)
        self.input_field.setPlaceholderText(label)
        self.add_widget(self.input_field)

        # Buttons
        ok_button = PrimaryButton("OK")
        ok_button.clicked.connect(self.on_ok)

        cancel_button = SecondaryButton("Cancel")
        cancel_button.clicked.connect(self.reject)

        self.add_buttons([cancel_button, ok_button])

    def on_ok(self):
        """Handle OK button click."""
        value = self.input_field.text().strip()
        if value:
            self.set_result("value", value)
            self.accept()


class FormDialog(BaseDialog):
    """Dialog for form input with multiple fields."""

    def __init__(self, title: str, fields: Dict[str, str], parent=None):
        """
        fields: Dict of field_name -> label
        """
        super().__init__(title, parent)
        self.fields = {}
        self._field_layouts = {}

        items = list(fields.items())
        # Split into two columns when the form is long
        if len(items) > 8:
            from PyQt6.QtWidgets import QHBoxLayout
            hbox = QHBoxLayout()
            hbox.setSpacing(Theme.SPACING_LG)
            left = QFormLayout()
            right = QFormLayout()
            left.setSpacing(Theme.SPACING_MD)
            right.setSpacing(Theme.SPACING_MD)
            mid = (len(items) + 1) // 2
            for field_name, label in items[:mid]:
                field = QLineEdit()
                field.setPlaceholderText(label)
                left.addRow(f"{label}:", field)
                self.fields[field_name] = field
                self._field_layouts[field_name] = left
            for field_name, label in items[mid:]:
                field = QLineEdit()
                field.setPlaceholderText(label)
                right.addRow(f"{label}:", field)
                self.fields[field_name] = field
                self._field_layouts[field_name] = right
            hbox.addLayout(left)
            hbox.addLayout(right)
            self.add_layout(hbox)
            self.form_layout = left  # primary ref for compatibility
        else:
            self.form_layout = QFormLayout()
            self.form_layout.setSpacing(Theme.SPACING_MD)
            for field_name, label in items:
                field = QLineEdit()
                field.setPlaceholderText(label)
                self.form_layout.addRow(f"{label}:", field)
                self.fields[field_name] = field
                self._field_layouts[field_name] = self.form_layout
            self.add_layout(self.form_layout)

        # Buttons
        ok_button = PrimaryButton("Save")
        ok_button.clicked.connect(self.on_ok)

        cancel_button = SecondaryButton("Cancel")
        cancel_button.clicked.connect(self.reject)

        self.add_buttons([cancel_button, ok_button])

    def set_combo(self, field_name: str, items: list, current: str = None):
        """Replace a line-edit field with a QComboBox populated with items."""
        from PyQt6.QtWidgets import QComboBox
        old = self.fields[field_name]
        layout = self._field_layouts.get(field_name, self.form_layout)
        row, role = layout.getWidgetPosition(old)
        label_widget = layout.labelForField(old)
        label_text = label_widget.text() if label_widget else field_name
        combo = QComboBox()
        combo.addItems([str(i) for i in items])
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(10)
        combo.setMaximumWidth(300)
        if current is not None:
            combo.setCurrentText(str(current))
        layout.removeRow(row)
        layout.insertRow(row, f"{label_text}:", combo)
        self.fields[field_name] = combo
        return combo

    def on_ok(self):
        """Handle OK button click."""
        data = {}
        for field_name, field in self.fields.items():
            if hasattr(field, "currentText"):
                data[field_name] = field.currentText().strip()
            else:
                data[field_name] = field.text().strip()
        self.result_data.update(data)
        self.accept()


class MessageDialog(QDialog):
    """Simple message dialog."""

    def __init__(self, title: str, message: str, parent=None, message_type: str = "info"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_XL, Theme.SPACING_XL, Theme.SPACING_XL, Theme.SPACING_XL)
        layout.setSpacing(Theme.SPACING_LG)

        # Icon based on message type
        icon_text = {
            "info": "ℹ",
            "warning": "",
            "error": "",
            "success": ""
        }.get(message_type, "ℹ")

        icon_label = QLabel(icon_text)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("font-size: 48pt;")
        layout.addWidget(icon_label)

        # Message
        message_label = QLabel(message)
        message_label.setWordWrap(True)
        message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(message_label)

        # OK button
        ok_button = PrimaryButton("OK")
        ok_button.clicked.connect(self.accept)
        layout.addWidget(ok_button, alignment=Qt.AlignmentFlag.AlignCenter)


# Convenience functions
def show_info(title: str, message: str, parent=None):
    """Show an info message dialog."""
    dialog = MessageDialog(title, message, parent, "info")
    dialog.exec()


def show_warning(title: str, message: str, parent=None):
    """Show a warning message dialog."""
    dialog = MessageDialog(title, message, parent, "warning")
    dialog.exec()


def show_error(title: str, message: str, parent=None):
    """Show an error message dialog."""
    dialog = MessageDialog(title, message, parent, "error")
    dialog.exec()


def show_success(title: str, message: str, parent=None):
    """Show a success message dialog."""
    dialog = MessageDialog(title, message, parent, "success")
    dialog.exec()


def confirm(title: str, message: str, parent=None) -> bool:
    """Show a confirmation dialog. Returns True if confirmed."""
    dialog = ConfirmDialog(title, message, parent)
    return dialog.exec() == QDialog.DialogCode.Accepted


def get_input(title: str, label: str, parent=None, default_value: str = "") -> Optional[str]:
    """Show an input dialog. Returns the input value or None if cancelled."""
    dialog = InputDialog(title, label, parent, default_value)
    if dialog.exec() == QDialog.DialogCode.Accepted:
        return dialog.get_result("value")
    return None
