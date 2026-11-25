"""
Grading configuration UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QDoubleSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout, QTabWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.grading.grading_service import GradingService
from database.models.grading_policy import GradingPolicy
from database.models.grade_definition import GradeDefinition
import logging

logger = logging.getLogger(__name__)


class GradingConfigurationWidget(QWidget):
    """Grading configuration widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.policies = []
        self.grade_definitions = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)
        
        # Title
        title = QLabel("Grading Configuration")
        title.setProperty("title", True)
        layout.addWidget(title)
        
        # Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Create tabs
        self.create_policy_tab()
        self.create_grade_scale_tab()
        self.load_policies()
    
    def create_policy_tab(self):
        """Create grading policy management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Grading Policies")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        add_btn = PrimaryButton("Add Policy")
        add_btn.clicked.connect(self.add_policy)
        toolbar.addWidget(add_btn)
        
        edit_btn = SecondaryButton("Edit")
        edit_btn.clicked.connect(self.edit_policy)
        toolbar.addWidget(edit_btn)
        
        delete_btn = DangerButton("Delete")
        delete_btn.clicked.connect(self.delete_policy)
        toolbar.addWidget(delete_btn)
        
        set_current_btn = SecondaryButton("Set as Current")
        set_current_btn.clicked.connect(self.set_current_policy)
        toolbar.addWidget(set_current_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_policies)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        
        # Policy count
        self.count_label = QLabel("0 policies")
        toolbar.addWidget(self.count_label)
        
        layout.addLayout(toolbar)
        
        # Table
        self.policy_table = DataTable()
        self.policy_table.set_columns([
            "ID", "Name", "Description", "Current", "Actions"
        ])
        self.policy_table.row_double_clicked.connect(self.edit_policy)
        layout.addWidget(self.policy_table)
        
        self.tabs.addTab(tab, "Grading Policies")
    
    def create_grade_scale_tab(self):
        """Create grade scale management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Grade Scale Definitions")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Policy selection
        policy_layout = QHBoxLayout()
        policy_label = QLabel("Select Policy:")
        policy_layout.addWidget(policy_label)
        
        self.policy_combo = QComboBox()
        self.policy_combo.setEditable(False)
        self.policy_combo.currentTextChanged.connect(self.load_grade_definitions)
        policy_layout.addWidget(self.policy_combo)
        
        layout.addLayout(policy_layout)
        
        # Validation status
        self.validation_label = QLabel("")
        self.validation_label.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(self.validation_label)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        add_btn = PrimaryButton("Add Grade")
        add_btn.clicked.connect(self.add_grade_definition)
        toolbar.addWidget(add_btn)
        
        edit_btn = SecondaryButton("Edit")
        edit_btn.clicked.connect(self.edit_grade_definition)
        toolbar.addWidget(edit_btn)
        
        delete_btn = DangerButton("Delete")
        delete_btn.clicked.connect(self.delete_grade_definition)
        toolbar.addWidget(delete_btn)
        
        validate_btn = SecondaryButton("Validate Scale")
        validate_btn.clicked.connect(self.validate_grade_scale)
        toolbar.addWidget(validate_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_grade_definitions)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        
        # Grade count
        self.grade_count_label = QLabel("0 grades")
        toolbar.addWidget(self.grade_count_label)
        
        layout.addLayout(toolbar)
        
        # Table
        self.grade_table = DataTable()
        self.grade_table.set_columns([
            "ID", "Symbol", "Min %", "Max %", "Grade Points", "Description", "Actions"
        ])
        self.grade_table.row_double_clicked.connect(self.edit_grade_definition)
        layout.addWidget(self.grade_table)
        
        self.tabs.addTab(tab, "Grade Scale")
    
    def load_policies(self):
        """Load grading policies."""
        try:
            with get_session() as session:
                service = GradingService(session)
                policies = service.get_all_policies()
                self.policies = policies
                self.display_policies(policies)
                
                # Update policy combo
                self.policy_combo.clear()
                for policy in policies:
                    display_text = f"{policy.name} {'(Current)' if policy.is_current else ''}"
                    self.policy_combo.addItem(display_text, policy.policy_id)
                
                # Load grade definitions for first policy
                if policies:
                    self.load_grade_definitions()
                
        except Exception as e:
            logger.error(f"Error loading policies: {e}")
            notify_error(self, "Error", f"Failed to load policies: {e}")
    
    def display_policies(self, policies):
        """Display policies in the table."""
        data = []
        for policy in policies:
            data.append({
                "ID": policy.policy_id,
                "Name": policy.name,
                "Effective From": str(policy.effective_from) if policy.effective_from else "N/A",
                "Current": "Yes" if policy.is_current else "No",
                "Actions": "Edit/Delete/Set Current"
            })
        
        self.policy_table.set_data(data)
        self.count_label.setText(f"{len(policies)} policies")
    
    def load_grade_definitions(self):
        """Load grade definitions for selected policy."""
        policy_id = self.policy_combo.currentData()
        
        if not policy_id:
            self.grade_table.clear()
            return
        
        try:
            with get_session() as session:
                service = GradingService(session)
                grades = service.get_grade_definitions_by_policy(policy_id)
                self.grade_definitions = grades
                self.display_grade_definitions(grades)
                
                # Validate grade scale
                validation = service.validate_grade_scale(policy_id)
                if validation["valid"]:
                    self.validation_label.setText(f" Grade scale is valid ({validation['grade_count']} grades)")
                    self.validation_label.setStyleSheet(f"color: {Theme.COLOR_SUCCESS.name()};")
                else:
                    issues_text = "; ".join(validation["issues"])
                    self.validation_label.setText(f" Grade scale issues: {issues_text}")
                    self.validation_label.setStyleSheet(f"color: {Theme.COLOR_REJECTED.name()};")
                
        except Exception as e:
            logger.error(f"Error loading grade definitions: {e}")
            notify_error(self, "Error", f"Failed to load grade definitions: {e}")
    
    def display_grade_definitions(self, grades):
        """Display grade definitions in the table."""
        data = []
        for grade in grades:
            data.append({
                "ID": grade.grade_id,
                "Symbol": grade.grade_symbol,
                "Min %": grade.min_percentage,
                "Max %": grade.max_percentage,
                "Grade Points": grade.grade_points,
                "Pass/Fail": grade.pass_fail or "N/A",
                "Actions": "Edit/Delete"
            })
        
        self.grade_table.set_data(data)
        self.grade_count_label.setText(f"{len(grades)} grades")
    
    def add_policy(self):
        """Add a new grading policy."""
        dialog = FormDialog("Add Grading Policy", {
            "name": "Policy Name",
            "description": "Description",
            "is_current": "Set as Current"
        }, self)
        
        # Set is_current as dropdown
        dialog.set_combo("is_current", ["No", "Yes"], "No")
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                data["is_current"] = data["is_current"] == "Yes"
                
                with get_session() as session:
                    service = GradingService(session)
                    policy = service.create_policy(data)
                    
                    # Set as current if requested
                    if data["is_current"]:
                        service.set_current_policy(policy.policy_id)
                    
                    notify_info(self, "Success", "Grading policy created successfully")
                    self.load_policies()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create policy: {e}")
    
    def edit_policy(self, row: int = None):
        """Edit a grading policy."""
        data = self.policy_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a policy to edit")
            return
        
        policy_id = data["ID"]
        
        try:
            with get_session() as session:
                policy = session.query(GradingPolicy).filter(GradingPolicy.policy_id == policy_id).first()
                if not policy:
                    notify_warning(self, "Error", "Policy not found")
                    return
                
                dialog = FormDialog("Edit Grading Policy", {
                    "name": "Policy Name",
                    "description": "Description"
                }, self)
                
                # Pre-fill form
                dialog.fields["name"].setText(policy.name)
                dialog.fields["description"].setText("")
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    
                    service = GradingService(session)
                    service.update_policy(policy_id, update_data)
                    notify_info(self, "Success", "Policy updated successfully")
                    self.load_policies()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update policy: {e}")
    
    def delete_policy(self):
        """Delete a grading policy."""
        data = self.policy_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a policy to delete")
            return
        
        policy_id = data["ID"]
        policy_name = data["Name"]
        
        # Confirm deletion
        if not ConfirmDialog("Confirm Delete", f"Are you sure you want to delete policy '{policy_name}'?", self).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = GradingService(session)
                service.delete_policy(policy_id)
                notify_info(self, "Success", "Policy deleted successfully")
                self.load_policies()
        except Exception as e:
            notify_error(self, "Error", f"Failed to delete policy: {e}")
    
    def set_current_policy(self):
        """Set selected policy as current."""
        data = self.policy_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a policy")
            return
        
        policy_id = data["ID"]
        policy_name = data["Name"]
        
        # Confirm
        if not ConfirmDialog("Set Current Policy", f"Set '{policy_name}' as the current grading policy?", self).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = GradingService(session)
                service.set_current_policy(policy_id)
                notify_info(self, "Success", "Policy set as current")
                self.load_policies()
        except Exception as e:
            notify_error(self, "Error", f"Failed to set current policy: {e}")
    
    def add_grade_definition(self):
        """Add a new grade definition."""
        policy_id = self.policy_combo.currentData()
        if not policy_id:
            notify_warning(self, "Warning", "Please select a policy first")
            return
        
        dialog = FormDialog("Add Grade Definition", {
            "symbol": "Grade Symbol (e.g., A+, A, B+)",
            "min_percentage": "Minimum Percentage",
            "max_percentage": "Maximum Percentage",
            "grade_points": "Grade Points",
            "description": "Description"
        }, self)
        
        # Set numeric validators
        dialog.fields["min_percentage"].setValidator(QDoubleValidator())
        dialog.fields["max_percentage"].setValidator(QDoubleValidator())
        dialog.fields["grade_points"].setValidator(QDoubleValidator())
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                data["policy_id"] = policy_id
                data["min_percentage"] = float(data["min_percentage"])
                data["max_percentage"] = float(data["max_percentage"])
                data["grade_points"] = float(data["grade_points"])
                
                with get_session() as session:
                    service = GradingService(session)
                    service.create_grade_definition(data)
                    notify_info(self, "Success", "Grade definition created successfully")
                    self.load_grade_definitions()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create grade definition: {e}")
    
    def edit_grade_definition(self, row: int = None):
        """Edit a grade definition."""
        data = self.grade_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a grade to edit")
            return
        
        grade_id = data["ID"]
        
        try:
            with get_session() as session:
                grade = session.query(GradeDefinition).filter(GradeDefinition.grade_id == grade_id).first()
                if not grade:
                    notify_warning(self, "Error", "Grade definition not found")
                    return
                
                dialog = FormDialog("Edit Grade Definition", {
                    "symbol": "Grade Symbol",
                    "min_percentage": "Minimum Percentage",
                    "max_percentage": "Maximum Percentage",
                    "grade_points": "Grade Points",
                    "description": "Description"
                }, self)
                
                # Pre-fill form
                dialog.fields["symbol"].setText(grade.grade_symbol)
                dialog.fields["min_percentage"].setText(str(grade.min_percentage))
                dialog.fields["max_percentage"].setText(str(grade.max_percentage))
                dialog.fields["grade_points"].setText(str(grade.grade_points))
                dialog.fields["description"].setText("")
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    update_data["min_percentage"] = float(update_data["min_percentage"])
                    update_data["max_percentage"] = float(update_data["max_percentage"])
                    update_data["grade_points"] = float(update_data["grade_points"])
                    
                    service = GradingService(session)
                    service.update_grade_definition(grade_id, update_data)
                    notify_info(self, "Success", "Grade definition updated successfully")
                    self.load_grade_definitions()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update grade definition: {e}")
    
    def delete_grade_definition(self):
        """Delete a grade definition."""
        data = self.grade_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a grade to delete")
            return
        
        grade_id = data["ID"]
        grade_symbol = data["Symbol"]
        
        # Confirm deletion
        if not ConfirmDialog("Confirm Delete", f"Are you sure you want to delete grade '{grade_symbol}'?", self).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = GradingService(session)
                service.delete_grade_definition(grade_id)
                notify_info(self, "Success", "Grade definition deleted successfully")
                self.load_grade_definitions()
        except Exception as e:
            notify_error(self, "Error", f"Failed to delete grade definition: {e}")
    
    def validate_grade_scale(self):
        """Validate the current grade scale."""
        policy_id = self.policy_combo.currentData()
        if not policy_id:
            notify_warning(self, "Warning", "Please select a policy")
            return
        
        try:
            with get_session() as session:
                service = GradingService(session)
                validation = service.validate_grade_scale(policy_id)
                
                if validation["valid"]:
                    notify_info(
                        self, "Validation Result",
                        f"Grade scale is valid!\n\n"
                        f"Grade count: {validation['grade_count']}\n"
                        f"Coverage: 0-100%"
                    )
                else:
                    issues_text = "\n".join(validation["issues"])
                    notify_warning(
                        self, "Validation Issues",
                        f"Grade scale has issues:\n\n{issues_text}"
                    )
                
                self.load_grade_definitions()  # Refresh validation display
                
        except Exception as e:
            notify_error(self, "Error", f"Failed to validate grade scale: {e}")


# Import validators
from PyQt6.QtGui import QDoubleValidator
from ui.shared.components.notifications import notify_info, notify_warning, notify_error
