"""
Student management UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout, QFileDialog,
    QProgressBar, QTextEdit
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.students.student_service import StudentService
from services.academic_structure.structure_service import AcademicStructureService
from database.models.student import Student
from database.models.user import User
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
import csv
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class StudentManagementWidget(QWidget):
    """Student management widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.students = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)
        
        # Title
        title = QLabel("Student Management")
        title.setProperty("title", True)
        layout.addWidget(title)
        
        # Search and filter bar
        filter_layout = QHBoxLayout()
        
        # Search
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name, student number, or email...")
        self.search_input.textChanged.connect(self.search_students)
        filter_layout.addWidget(self.search_input)
        
        # Status filter
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All", "Active", "Suspended", "Graduated", "Withdrawn", "Deferred"])
        self.status_filter.currentTextChanged.connect(self.filter_students)
        filter_layout.addWidget(self.status_filter)
        
        # Programme filter
        self.programme_filter = QComboBox()
        self.programme_filter.addItem("All Programmes")
        self.programme_filter.currentTextChanged.connect(self.filter_students)
        filter_layout.addWidget(self.programme_filter)
        
        # Level filter
        self.level_filter = QComboBox()
        self.level_filter.addItem("All Levels")
        self.level_filter.currentTextChanged.connect(self.filter_students)
        filter_layout.addWidget(self.level_filter)
        
        layout.addLayout(filter_layout)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        add_btn = PrimaryButton("Add Student")
        add_btn.clicked.connect(self.add_student)
        toolbar.addWidget(add_btn)
        
        edit_btn = SecondaryButton("Edit")
        edit_btn.clicked.connect(self.edit_student)
        toolbar.addWidget(edit_btn)
        
        delete_btn = DangerButton("Delete")
        delete_btn.clicked.connect(self.delete_student)
        toolbar.addWidget(delete_btn)
        
        import_btn = SecondaryButton("Import CSV")
        import_btn.clicked.connect(self.import_csv)
        toolbar.addWidget(import_btn)
        
        export_btn = SecondaryButton("Export CSV")
        export_btn.clicked.connect(self.export_csv)
        toolbar.addWidget(export_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_students)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        
        # Student count
        self.count_label = QLabel("0 students")
        toolbar.addWidget(self.count_label)
        
        layout.addLayout(toolbar)
        
        # Table
        self.student_table = DataTable()
        self.student_table.set_columns([
            "ID", "Student Number", "Name", "Email", "Phone", 
            "Programme", "Level", "Status", "Admission Year", "Actions"
        ])
        self.student_table.row_double_clicked.connect(self.edit_student)
        layout.addWidget(self.student_table)
        
        # Load programmes and levels for filters
        self.load_filters()
        
        # Load students
        self.load_students()
    
    def load_filters(self):
        """Load filter dropdowns."""
        try:
            with get_session() as session:
                # Load programmes
                programmes = session.query(Programme).all()
                for prog in programmes:
                    self.programme_filter.addItem(f"{prog.programme_id} - {prog.name}")
                
                # Load levels
                levels = session.query(AcademicLevel).all()
                for level in levels:
                    self.level_filter.addItem(f"{level.level_id} - {level.name}")
        except Exception as e:
            logger.error(f"Error loading filters: {e}")
    
    def load_students(self):
        """Load all students."""
        try:
            with get_session() as session:
                service = StudentService(session)
                self.students = service.get_all_students()
                self.display_students(self.students)
        except Exception as e:
            logger.error(f"Error loading students: {e}")
            notify_error(self, "Error", f"Failed to load students: {e}")
    
    def display_students(self, students):
        """Display students in the table."""
        data = []
        with get_session() as session:
            user_ids = [s.user_id for s in students]
            users = {u.user_id: u.email for u in
                     session.query(User).filter(User.user_id.in_(user_ids)).all()} if user_ids else {}
        for student in students:
            programme_name = "N/A"
            if student.programme_id:
                with get_session() as session:
                    prog = session.query(Programme).filter(Programme.programme_id == student.programme_id).first()
                    if prog:
                        programme_name = prog.name

            level_name = "N/A"
            if student.level_id:
                with get_session() as session:
                    level = session.query(AcademicLevel).filter(AcademicLevel.level_id == student.level_id).first()
                    if level:
                        level_name = level.name

            data.append({
                "ID": student.student_id,
                "Student Number": student.student_number,
                "Name": student.full_name,
                "Email": users.get(student.user_id, "N/A"),
                "Phone": student.phone or "N/A",
                "Programme": programme_name,
                "Level": level_name,
                "Status": student.status,
                "Admission Year": student.admission_year or "N/A",
                "Actions": "Edit/Delete"
            })
        
        self.student_table.set_data(data)
        self.count_label.setText(f"{len(students)} students")
    
    def search_students(self):
        """Search students."""
        query = self.search_input.text().strip()
        if not query:
            self.load_students()
            return
        
        try:
            with get_session() as session:
                service = StudentService(session)
                students = service.search_students(query)
                self.display_students(students)
        except Exception as e:
            logger.error(f"Error searching students: {e}")
    
    def filter_students(self):
        """Filter students by criteria."""
        status = self.status_filter.currentText()
        programme_text = self.programme_filter.currentText()
        level_text = self.level_filter.currentText()
        
        try:
            with get_session() as session:
                service = StudentService(session)
                
                filters = {}
                if status != "All":
                    filters["status"] = status
                
                if programme_text != "All Programmes":
                    programme_id = int(programme_text.split(" - ")[0])
                    filters["programme_id"] = programme_id
                
                if level_text != "All Levels":
                    level_id = int(level_text.split(" - ")[0])
                    filters["level_id"] = level_id
                
                students = service.filter_students(**filters)
                self.display_students(students)
        except Exception as e:
            logger.error(f"Error filtering students: {e}")
    
    def add_student(self):
        """Add a new student."""
        # Get programmes and levels for dropdowns
        try:
            with get_session() as session:
                programmes = session.query(Programme).all()
                levels = session.query(AcademicLevel).all()
        except Exception as e:
            notify_error(self, "Error", f"Failed to load data: {e}")
            return
        
        dialog = FormDialog("Add Student", {
            "student_number": "Student Number",
            "first_name": "First Name",
            "last_name": "Last Name",
            "other_names": "Other Names",
            "email": "Email",
            "username": "Username",
            "password": "Password",
            "phone": "Phone",
            "programme_id": "Programme",
            "level_id": "Level",
            "admission_year": "Admission Year",
            "current_level": "Current Level",
            "status": "Status"
        }, self)
        
        # Set dropdowns
        dialog.set_combo("programme_id",
                         ["Select Programme"] + [f"{p.programme_id} - {p.name}" for p in programmes])
        dialog.set_combo("level_id",
                         ["Select Level"] + [f"{l.level_id} - {l.name}" for l in levels])
        dialog.set_combo("status", ["Active", "Suspended", "Graduated", "Withdrawn", "Deferred"])

        # Set password field
        dialog.fields["password"].setEchoMode(QLineEdit.EchoMode.Password)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                # Extract IDs from dropdowns
                if data["programme_id"] != "Select Programme":
                    data["programme_id"] = int(data["programme_id"].split(" - ")[0])
                else:
                    data["programme_id"] = None
                
                if data["level_id"] != "Select Level":
                    data["level_id"] = int(data["level_id"].split(" - ")[0])
                else:
                    data["level_id"] = None
                
                # Convert numeric fields (empty string -> None)
                data["admission_year"] = int(data["admission_year"]) if str(data.get("admission_year") or "").strip() else None
                data["current_level"] = int(data["current_level"]) if str(data.get("current_level") or "").strip() else None
                
                password = data.pop("password")

                with get_session() as session:
                    # If username already exists as a Student account without a
                    # profile, link the profile to that user instead of failing
                    existing_user = session.query(User).filter(
                        User.username == data["username"]).first()
                    if existing_user:
                        if existing_user.role != "Student":
                            raise ValueError(f"Username '{data['username']}' is used by a {existing_user.role} account")
                        if session.query(Student).filter(Student.user_id == existing_user.user_id).first():
                            raise ValueError(f"Student profile already exists for '{data['username']}'")
                        service = StudentService(session)
                        service.create_student(data, password, user_id=existing_user.user_id)
                    else:
                        service = StudentService(session)
                        service.create_student(data, password)
                    notify_info(self, "Success", "Student created successfully")
                    self.load_students()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create student: {e}")
    
    def edit_student(self, row: int = None):
        """Edit a student."""
        data = self.student_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a student to edit")
            return
        
        student_id = data["ID"]
        
        try:
            with get_session() as session:
                student = session.query(Student).filter(Student.student_id == student_id).first()
                if not student:
                    notify_warning(self, "Error", "Student not found")
                    return
                
                # Get programmes and levels
                programmes = session.query(Programme).all()
                levels = session.query(AcademicLevel).all()
                
                dialog = FormDialog("Edit Student", {
                    "student_number": "Student Number",
                    "first_name": "First Name",
                    "last_name": "Last Name",
                    "other_names": "Other Names",
                    "email": "Email",
                    "username": "Username",
                    "phone": "Phone",
                    "programme_id": "Programme",
                    "level_id": "Level",
                    "admission_year": "Admission Year",
                    "current_level": "Current Level",
                    "status": "Status"
                }, self)
                
                # Pre-fill form
                dialog.fields["student_number"].setText(student.student_number)
                dialog.fields["first_name"].setText(student.first_name)
                dialog.fields["last_name"].setText(student.last_name)
                dialog.fields["other_names"].setText(student.other_names or "")
                dialog.fields["email"].setText(student.user.email)
                dialog.fields["username"].setText(student.user.username)
                dialog.fields["phone"].setText(student.phone or "")
                
                # Set dropdowns
                prog_items = ["Select Programme"] + [f"{p.programme_id} - {p.name}" for p in programmes]
                prog_current = next((f"{p.programme_id} - {p.name}" for p in programmes
                                     if student.programme_id == p.programme_id), None)
                dialog.set_combo("programme_id", prog_items, prog_current)

                lvl_items = ["Select Level"] + [f"{l.level_id} - {l.name}" for l in levels]
                lvl_current = next((f"{l.level_id} - {l.name}" for l in levels
                                    if student.level_id == l.level_id), None)
                dialog.set_combo("level_id", lvl_items, lvl_current)

                dialog.set_combo("status", ["Active", "Suspended", "Graduated", "Withdrawn", "Deferred"],
                                 student.status)
                
                if student.admission_year:
                    dialog.fields["admission_year"].setText(str(student.admission_year))
                if student.current_level:
                    dialog.fields["current_level"].setText(str(student.current_level))
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    
                    # Extract IDs from dropdowns
                    if update_data["programme_id"] != "Select Programme":
                        update_data["programme_id"] = int(update_data["programme_id"].split(" - ")[0])
                    else:
                        update_data["programme_id"] = None
                    
                    if update_data["level_id"] != "Select Level":
                        update_data["level_id"] = int(update_data["level_id"].split(" - ")[0])
                    else:
                        update_data["level_id"] = None
                    
                    # Convert numeric fields (empty string -> None)
                    update_data["admission_year"] = int(update_data["admission_year"]) if str(update_data.get("admission_year") or "").strip() else None
                    update_data["current_level"] = int(update_data["current_level"]) if str(update_data.get("current_level") or "").strip() else None
                    
                    service = StudentService(session)
                    service.update_student(student_id, update_data)
                    notify_info(self, "Success", "Student updated successfully")
                    self.load_students()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update student: {e}")
    
    def delete_student(self):
        """Delete a student."""
        data = self.student_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a student to delete")
            return
        
        student_id = data["ID"]
        student_name = data["Name"]
        
        # Confirm deletion
        if not ConfirmDialog("Confirm Delete", f"Are you sure you want to delete student '{student_name}'? This will set their status to Withdrawn.", self).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = StudentService(session)
                service.delete_student(student_id)
                notify_info(self, "Success", "Student deleted successfully")
                self.load_students()
        except Exception as e:
            notify_error(self, "Error", f"Failed to delete student: {e}")
    
    def import_csv(self):
        """Import students from CSV."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Students CSV", "", "CSV Files (*.csv);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            # Read CSV file
            csv_data = []
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    csv_data.append(row)
            
            if not csv_data:
                notify_warning(self, "Warning", "CSV file is empty")
                return
            
            # Show progress
            progress = QProgressBar()
            progress.setMaximum(len(csv_data))
            progress.setValue(0)
            
            # Import students
            with get_session() as session:
                service = StudentService(session)
                results = service.import_students_from_csv(csv_data)
            
            # Show results
            message = f"Import completed:\n\n"
            message += f" Successful: {results['success']}\n"
            message += f" Failed: {results['failed']}\n"
            
            if results['errors']:
                message += f"\nErrors:\n"
                for error in results['errors'][:10]:  # Show first 10 errors
                    message += f"  - {error}\n"
                if len(results['errors']) > 10:
                    message += f"  ... and {len(results['errors']) - 10} more errors\n"
            
            notify_info(self, "Import Results", message)
            self.load_students()
            
        except Exception as e:
            logger.error(f"Error importing CSV: {e}")
            notify_error(self, "Error", f"Failed to import CSV: {e}")
    
    def export_csv(self):
        """Export students to CSV."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Students CSV", "students.csv", "CSV Files (*.csv);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            with get_session() as session:
                service = StudentService(session)
                csv_data = service.export_students_to_csv(self.students)
            
            # Write CSV file
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                if csv_data:
                    writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                    writer.writeheader()
                    writer.writerows(csv_data)
            
            notify_info(self, "Success", f"Students exported to {file_path}")
            
        except Exception as e:
            logger.error(f"Error exporting CSV: {e}")
            notify_error(self, "Error", f"Failed to export CSV: {e}")
