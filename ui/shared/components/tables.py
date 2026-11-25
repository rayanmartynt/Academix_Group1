"""
Custom table components with sorting, filtering, and pagination.
"""
from PyQt6.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QMenu, QInputDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from ui.shared.styles.theme import Theme
from typing import List, Dict, Any


class DataTable(QTableWidget):
    """
    Enhanced table widget with sorting, filtering, and data management.
    """

    # Signals
    row_selected = pyqtSignal(int)  # row index
    row_double_clicked = pyqtSignal(int)  # row index
    data_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = []
        self.columns = []
        self.sort_column = -1
        self.sort_order = Qt.SortOrder.AscendingOrder
        self.init_ui()

    def init_ui(self):
        """Initialize the table UI."""
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSortingEnabled(True)
        self.setWordWrap(True)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.setStyleSheet(f"""
            QTableWidget {{
                border: 1px solid {Theme.COLOR_TEXT_LIGHT.name()};
                border-radius: {Theme.BORDER_RADIUS_SM}px;
                background-color: white;
                gridline-color: {Theme.COLOR_SURFACE.name()};
            }}
            QTableWidget::item {{
                padding: {Theme.SPACING_SM}px;
                border: none;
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
        """)

        self.itemSelectionChanged.connect(self.on_selection_changed)
        self.itemDoubleClicked.connect(self.on_double_clicked)

    def set_columns(self, columns: List[str]):
        """Set the table columns."""
        self.columns = columns
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels(columns)
        self.horizontalHeader().setStretchLastSection(True)

    def set_data(self, data: List[Dict[str, Any]]):
        """
        Set the table data.
        data: List of dictionaries with keys matching column names.
        """
        self.data = data
        self.setRowCount(len(data))

        for row_idx, row_data in enumerate(data):
            for col_idx, column in enumerate(self.columns):
                value = row_data.get(column, "")
                item = QTableWidgetItem(str(value))
                item.setData(Qt.ItemDataRole.UserRole, row_data)
                self.setItem(row_idx, col_idx, item)

        self.resizeColumnsToContents()
        self.data_changed.emit()

    def get_selected_row_data(self) -> Dict[str, Any]:
        """Get the data of the selected row."""
        selected_items = self.selectedItems()
        if not selected_items:
            return {}
        return selected_items[0].data(Qt.ItemDataRole.UserRole)

    def get_all_data(self) -> List[Dict[str, Any]]:
        """Get all data in the table."""
        return self.data

    def clear(self):
        """Clear the table."""
        self.data = []
        self.setRowCount(0)
        self.data_changed.emit()

    def on_selection_changed(self):
        """Handle selection change."""
        selected_rows = self.selectionModel().selectedRows()
        if selected_rows:
            self.row_selected.emit(selected_rows[0].row())

    def on_double_clicked(self, item: QTableWidgetItem):
        """Handle double-click on item."""
        self.row_double_clicked.emit(item.row())

    def sort_by_column(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder):
        """Sort the table by a specific column."""
        self.sortItems(column, order)
        self.sort_column = column
        self.sort_order = order

    def filter_by_column(self, column: int, text: str):
        """Filter the table by text in a specific column."""
        for row in range(self.rowCount()):
            item = self.item(row, column)
            if item:
                if text.lower() in item.text().lower():
                    self.setRowHidden(row, False)
                else:
                    self.setRowHidden(row, True)

    def show_context_menu(self, position):
        """Show context menu for the table."""
        menu = QMenu(self)
        copy_action = menu.addAction("Copy")
        copy_action.triggered.connect(self.copy_selection)
        menu.exec(self.viewport().mapToGlobal(position))

    def copy_selection(self):
        """Copy selected cells to clipboard."""
        selected_ranges = self.selectedRanges()
        if not selected_ranges:
            return

        text = ""
        for range_obj in selected_ranges:
            for row in range(range_obj.topRow(), range_obj.bottomRow() + 1):
                row_data = []
                for col in range(range_obj.leftColumn(), range_obj.rightColumn() + 1):
                    item = self.item(row, col)
                    row_data.append(item.text() if item else "")
                text += "\t".join(row_data) + "\n"

        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(text)


class StatusTable(DataTable):
    """
    Table with status-based row coloring.
    """

    STATUS_COLORS = {
        "Draft": Theme.COLOR_PENDING,
        "Submitted": Theme.COLOR_SUBMITTED,
        "Under Review": Theme.COLOR_UNDER_REVIEW,
        "Rejected": Theme.COLOR_REJECTED,
        "Approved": Theme.COLOR_APPROVED,
        "Published": Theme.COLOR_PUBLISHED,
        "GNS": Theme.COLOR_GNS,
        "DNA": Theme.COLOR_DNA,
        "DNS": Theme.COLOR_DNS,
    }

    def __init__(self, status_column: str = "status", parent=None):
        super().__init__(parent)
        self.status_column = status_column

    def set_data(self, data: List[Dict[str, Any]]):
        """Set data and apply status coloring."""
        super().set_data(data)

        status_idx = self.columns.index(self.status_column) if self.status_column in self.columns else -1
        if status_idx == -1:
            return

        for row in range(self.rowCount()):
            item = self.item(row, status_idx)
            if item:
                status = item.text()
                color = self.STATUS_COLORS.get(status)
                if color:
                    item.setBackground(color.lighter(180))


class ReadOnlyTable(DataTable):
    """Table that is read-only (no editing)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)


class EditableTable(DataTable):
    """Table that allows editing."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditTriggers(QAbstractItemView.EditTrigger.AllEditTriggers)
