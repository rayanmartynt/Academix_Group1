"""
Reusable UI components for Academix.
"""
from ui.shared.components.buttons import (
    PrimaryButton,
    SecondaryButton,
    DangerButton,
    SuccessButton,
    IconButton
)
from ui.shared.components.tables import (
    DataTable,
    StatusTable,
    ReadOnlyTable,
    EditableTable
)
from ui.shared.components.dialogs import (
    BaseDialog,
    ConfirmDialog,
    InputDialog,
    FormDialog,
    MessageDialog,
    show_info,
    show_warning,
    show_error,
    show_success,
    confirm,
    get_input
)
from ui.shared.components.cards import (
    StatCard,
    InfoCard,
    DashboardGrid
)

__all__ = [
    # Buttons
    "PrimaryButton",
    "SecondaryButton",
    "DangerButton",
    "SuccessButton",
    "IconButton",
    # Tables
    "DataTable",
    "StatusTable",
    "ReadOnlyTable",
    "EditableTable",
    # Dialogs
    "BaseDialog",
    "ConfirmDialog",
    "InputDialog",
    "FormDialog",
    "MessageDialog",
    "show_info",
    "show_warning",
    "show_error",
    "show_success",
    "confirm",
    "get_input",
    # Cards
    "StatCard",
    "InfoCard",
    "DashboardGrid",
]
