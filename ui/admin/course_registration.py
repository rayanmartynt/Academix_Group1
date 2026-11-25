"""
Course registration UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout, QFileDialog,
    QTextEdit, QTabWidget, QProgressBar
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.registration.registration_service import CourseRegistrationService
from services.students.student_service import StudentService
from services.courses.course_service import CourseService
from services.academic_structure.structure_service import AcademicStructureService
from database.models.course_registration import CourseRegistration
from database.models.student import Student
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import csv
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class CourseRegistrationWidget(QWidget):
    """Course registration widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.registrations = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)
        
        # Title
        title = QLabel("Course Registration")
        title.setProperty("title", True)
        layout.addWidget(title)
        
        # Tabs for different views
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Create tabs
        self.create_individual_registration_tab()
        self.create_bulk_registration_tab()
        self.create_registration_list_tab()
        self.create_roster_tab()

        # Load data after all tabs/combos exist
        self.load_registration_data()
    
    def create_individual_registration_tab(self):
        """Create individual registration tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Register Student for Course")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Form
        form_layout = QFormLayout()
        
        # Student selection
        self.student_combo = QComboBox()
        self.student_combo.setEditable(True)
        self.student_combo.setPlaceholderText("Select or search student...")
        form_layout.addRow("Student:", self.student_combo)
        
        # Course selection
        self.course_combo = QComboBox()
        self.course_combo.setEditable(True)
        self.course_combo.setPlaceholderText("Select or search course...")
        form_layout.addRow("Course:", self.course_combo)
        
        # Session selection
        self.session_combo = QComboBox()
        self.session_combo.setEditable(False)
        form_layout.addRow("Academic Session:", self.session_combo)
        
        # Semester selection
        self.semester_combo = QComboBox()
        self.semester_combo.setEditable(False)
        form_layout.addRow("Semester:", self.semester_combo)
        
        layout.addLayout(form_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        register_btn = PrimaryButton("Register")
        register_btn.clicked.connect(self.register_student)
        button_layout.addWidget(register_btn)
        
        clear_btn = SecondaryButton("Clear")
        clear_btn.clicked.connect(self.clear_form)
        button_layout.addWidget(clear_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Info label
        self.info_label = QLabel("")
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(self.info_label)
        
        layout.addStretch()
        
        self.tabs.addTab(tab, "Individual Registration")

    def create_bulk_registration_tab(self):
        """Create bulk registration tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Bulk Course Registration")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Instructions
        instructions = QLabel("""
Bulk registration allows you to register multiple students for courses at once.
You can either:
1. Select students and courses from dropdowns
2. Import from CSV file
        """)
        instructions.setWordWrap(True)
        instructions.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(instructions)
        
        # Session and semester selection
        session_layout = QHBoxLayout()
        
        session_label = QLabel("Academic Session:")
        session_layout.addWidget(session_label)
        
        self.bulk_session_combo = QComboBox()
        self.bulk_session_combo.setEditable(False)
        session_layout.addWidget(self.bulk_session_combo)
        
        semester_label = QLabel("Semester:")
        session_layout.addWidget(semester_label)
        
        self.bulk_semester_combo = QComboBox()
        self.bulk_semester_combo.setEditable(False)
        session_layout.addWidget(self.bulk_semester_combo)
        
        layout.addLayout(session_layout)
        
        # Student selection
        student_layout = QHBoxLayout()
        student_label = QLabel("Select Students:")
        student_layout.addWidget(student_label)
        
        self.bulk_student_combo = QComboBox()
        self.bulk_student_combo.setEditable(True)
        self.bulk_student_combo.setPlaceholderText("Select student to add...")
        student_layout.addWidget(self.bulk_student_combo)
        
        add_student_btn = SecondaryButton("Add")
        add_student_btn.clicked.connect(self.add_student_to_list)
        student_layout.addWidget(add_student_btn)
        
        layout.addLayout(student_layout)
        
        # Course selection
        course_layout = QHBoxLayout()
        course_label = QLabel("Select Course:")
        course_layout.addWidget(course_label)
        
        self.bulk_course_combo = QComboBox()
        self.bulk_course_combo.setEditable(True)
        self.bulk_course_combo.setPlaceholderText("Select course...")
        course_layout.addWidget(self.bulk_course_combo)
        
        layout.addLayout(course_layout)
        
        # Selected students list
        selected_label = QLabel("Selected Students:")
        layout.addWidget(selected_label)
        
        self.selected_students_list = QTextEdit()
        self.selected_students_list.setReadOnly(True)
        self.selected_students_list.setMaximumHeight(150)
        layout.addWidget(self.selected_students_list)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        register_all_btn = PrimaryButton("Register All")
        register_all_btn.clicked.connect(self.bulk_register)
        button_layout.addWidget(register_all_btn)
        
        import_csv_btn = SecondaryButton("Import CSV")
        import_csv_btn.clicked.connect(self.import_bulk_csv)
        button_layout.addWidget(import_csv_btn)
        
        clear_btn = SecondaryButton("Clear")
        clear_btn.clicked.connect(self.clear_bulk_form)
        button_layout.addWidget(clear_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Progress
        self.bulk_progress = QProgressBar()
        self.bulk_progress.setVisible(False)
        layout.addWidget(self.bulk_progress)
        
        layout.addStretch()
        
        self.tabs.addTab(tab, "Bulk Registration")
        
        # Initialize bulk data
        self.selected_students = []
    
    def create_registration_list_tab(self):
        """Create registration list tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Registration List")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Filters
        filter_layout = QHBoxLayout()
        
        # Session filter
        self.list_session_combo = QComboBox()
        self.list_session_combo.setEditable(False)
        self.list_session_combo.addItem("All Sessions")
        self.list_session_combo.currentTextChanged.connect(self.load_registrations)
        filter_layout.addWidget(self.list_session_combo)
        
        # Semester filter
        self.list_semester_combo = QComboBox()
        self.list_semester_combo.setEditable(False)
        self.list_semester_combo.addItem("All Semesters")
        self.list_semester_combo.currentTextChanged.connect(self.load_registrations)
        filter_layout.addWidget(self.list_semester_combo)
        
        # Status filter
        self.list_status_combo = QComboBox()
        self.list_status_combo.addItems(["All", "Registered", "Dropped", "Completed"])
        self.list_status_combo.currentTextChanged.connect(self.load_registrations)
        filter_layout.addWidget(self.list_status_combo)
        
        layout.addLayout(filter_layout)
        
        # Table
        self.registration_table = DataTable()
        self.registration_table.set_columns([
            "ID", "Student Number", "Student Name", "Course Code", 
            "Course Title", "Session", "Semester", "Status", "Date", "Actions"
        ])
        self.registration_table.row_double_clicked.connect(self.view_registration_details)
        layout.addWidget(self.registration_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        unregister_btn = DangerButton("Unregister")
        unregister_btn.clicked.connect(self.unregister_student)
        button_layout.addWidget(unregister_btn)
        
        export_btn = SecondaryButton("Export CSV")
        export_btn.clicked.connect(self.export_registrations)
        button_layout.addWidget(export_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_registrations)
        button_layout.addWidget(refresh_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        self.tabs.addTab(tab, "Registration List")
        
        # Load registrations
        self.load_registrations()
    
    def create_roster_tab(self):
        """Create course roster tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Course Roster")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Course selection
        course_layout = QHBoxLayout()
        course_label = QLabel("Select Course:")
        course_layout.addWidget(course_label)
        
        self.roster_course_combo = QComboBox()
        self.roster_course_combo.setEditable(True)
        self.roster_course_combo.setPlaceholderText("Select course...")
        self.roster_course_combo.currentTextChanged.connect(self.load_roster)
        course_layout.addWidget(self.roster_course_combo)
        
        # Session selection
        session_label = QLabel("Session:")
        course_layout.addWidget(session_label)
        
        self.roster_session_combo = QComboBox()
        self.roster_session_combo.setEditable(False)
        self.roster_session_combo.currentTextChanged.connect(self.load_roster)
        course_layout.addWidget(self.roster_session_combo)
        
        # Semester selection
        semester_label = QLabel("Semester:")
        course_layout.addWidget(semester_label)
        
        self.roster_semester_combo = QComboBox()
        self.roster_semester_combo.setEditable(False)
        self.roster_semester_combo.currentTextChanged.connect(self.load_roster)
        course_layout.addWidget(self.roster_semester_combo)
        
        layout.addLayout(course_layout)
        
        # Roster table
        self.roster_table = DataTable()
        self.roster_table.set_columns([
            "Student Number", "Student Name", "Email", "Phone", "Status"
        ])
        layout.addWidget(self.roster_table)
        
        # Info
        self.roster_info = QLabel("")
        self.roster_info.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(self.roster_info)
        
        self.tabs.addTab(tab, "Course Roster")
    
    def load_registration_data(self):
        """Load data for registration forms."""
        try:
            with get_session() as session:
                # Load students
                student_service = StudentService(session)
                students = student_service.get_active_students()
                
                # Clear and populate student combo
                self.student_combo.clear()
                self.bulk_student_combo.clear()
                
                for student in students:
                    display_text = f"{student.student_number} - {student.full_name}"
                    self.student_combo.addItem(display_text, student.student_id)
                    self.bulk_student_combo.addItem(display_text, student.student_id)
                
                # Load courses
                course_service = CourseService(session)
                courses = course_service.get_active_courses()
                
                # Clear and populate course combos
                self.course_combo.clear()
                self.bulk_course_combo.clear()
                self.roster_course_combo.clear()
                
                for course in courses:
                    display_text = f"{course.course_code} - {course.title} ({course.credit_units} credits)"
                    self.course_combo.addItem(display_text, course.course_id)
                    self.bulk_course_combo.addItem(display_text, course.course_id)
                    self.roster_course_combo.addItem(display_text, course.course_id)
                
                # Load sessions
                sessions = session.query(AcademicSession).all()
                
                # Clear and populate session combos
                self.session_combo.clear()
                self.bulk_session_combo.clear()
                self.list_session_combo.clear()
                self.roster_session_combo.clear()
                
                self.list_session_combo.addItem("All Sessions")
                
                for sess in sessions:
                    self.session_combo.addItem(sess.name, sess.session_id)
                    self.bulk_session_combo.addItem(sess.name, sess.session_id)
                    self.list_session_combo.addItem(sess.name, sess.session_id)
                    self.roster_session_combo.addItem(sess.name, sess.session_id)
                
                # Set current session if available
                current_session = session.query(AcademicSession).filter(AcademicSession.is_current == True).first()
                if current_session:
                    # Find and set current session in combos
                    for i in range(self.session_combo.count()):
                        if self.session_combo.itemData(i) == current_session.session_id:
                            self.session_combo.setCurrentIndex(i)
                            break
                    for i in range(self.bulk_session_combo.count()):
                        if self.bulk_session_combo.itemData(i) == current_session.session_id:
                            self.bulk_session_combo.setCurrentIndex(i)
                            break
                    for i in range(self.roster_session_combo.count()):
                        if self.roster_session_combo.itemData(i) == current_session.session_id:
                            self.roster_session_combo.setCurrentIndex(i)
                            break
                
                # Load semesters for current session
                self.load_semesters_for_session()
                
        except Exception as e:
            logger.error(f"Error loading registration data: {e}")
            notify_error(self, "Error", f"Failed to load registration data: {e}")
    
    def load_semesters_for_session(self):
        """Load semesters for the selected session."""
        try:
            session_id = self.session_combo.currentData()
            if not session_id:
                return
            
            with get_session() as session:
                semesters = session.query(Semester).filter(Semester.session_id == session_id).order_by(Semester.number).all()
                
                # Clear and populate semester combos
                self.semester_combo.clear()
                self.bulk_semester_combo.clear()
                self.list_semester_combo.clear()
                self.roster_semester_combo.clear()
                
                self.list_semester_combo.addItem("All Semesters")
                
                for sem in semesters:
                    self.semester_combo.addItem(sem.name, sem.semester_id)
                    self.bulk_semester_combo.addItem(sem.name, sem.semester_id)
                    self.list_semester_combo.addItem(sem.name, sem.semester_id)
                    self.roster_semester_combo.addItem(sem.name, sem.semester_id)
                
                # Set current semester if available
                current_semester = session.query(Semester).filter(Semester.is_current == True).first()
                if current_semester:
                    for i in range(self.semester_combo.count()):
                        if self.semester_combo.itemData(i) == current_semester.semester_id:
                            self.semester_combo.setCurrentIndex(i)
                            break
                    for i in range(self.bulk_semester_combo.count()):
                        if self.bulk_semester_combo.itemData(i) == current_semester.semester_id:
                            self.bulk_semester_combo.setCurrentIndex(i)
                            break
                    for i in range(self.roster_semester_combo.count()):
                        if self.roster_semester_combo.itemData(i) == current_semester.semester_id:
                            self.roster_semester_combo.setCurrentIndex(i)
                            break
                
        except Exception as e:
            logger.error(f"Error loading semesters: {e}")
    
    def register_student(self):
        """Register a student for a course."""
        student_id = self.student_combo.currentData()
        course_id = self.course_combo.currentData()
        session_id = self.session_combo.currentData()
        semester_id = self.semester_combo.currentData()
        
        if not all([student_id, course_id, session_id, semester_id]):
            notify_warning(self, "Warning", "Please select all required fields")
            return
        
        try:
            with get_session() as session:
                service = CourseRegistrationService(session)
                registration = service.register_student(student_id, course_id, session_id, semester_id)
                
                # Get student and course names for confirmation
                student = session.query(Student).filter(Student.student_id == student_id).first()
                course = session.query(Course).filter(Course.course_id == course_id).first()
                
                notify_info(
                    self, "Success", 
                    f"Student '{student.full_name}' registered for course '{course.course_code} - {course.title}'"
                )
                
                self.info_label.setText(f"Successfully registered {student.full_name} for {course.course_code}")
                self.clear_form()
                
        except Exception as e:
            notify_error(self, "Error", f"Failed to register student: {e}")
    
    def clear_form(self):
        """Clear the registration form."""
        self.student_combo.setCurrentIndex(-1)
        self.course_combo.setCurrentIndex(-1)
        self.session_combo.setCurrentIndex(-1)
        self.semester_combo.setCurrentIndex(-1)
        self.info_label.setText("")
    
    def add_student_to_list(self):
        """Add student to bulk registration list."""
        student_id = self.bulk_student_combo.currentData()
        if not student_id:
            notify_warning(self, "Warning", "Please select a student")
            return
        
        # Check if already added
        if any(s["id"] == student_id for s in self.selected_students):
            notify_warning(self, "Warning", "Student already added to list")
            return
        
        # Get student name
        student_text = self.bulk_student_combo.currentText()
        student_name = student_text.split(" - ", 1)[1] if " - " in student_text else student_text
        
        self.selected_students.append({
            "id": student_id,
            "name": student_name
        })
        
        self.update_selected_students_display()
    
    def update_selected_students_display(self):
        """Update the selected students display."""
        if not self.selected_students:
            self.selected_students_list.setText("No students selected")
            return
        
        text = ""
        for i, student in enumerate(self.selected_students, 1):
            text += f"{i}. {student['name']}\n"
        
        self.selected_students_list.setText(text)
    
    def clear_bulk_form(self):
        """Clear bulk registration form."""
        self.selected_students = []
        self.update_selected_students_display()
        self.bulk_student_combo.setCurrentIndex(-1)
        self.bulk_course_combo.setCurrentIndex(-1)
    
    def bulk_register(self):
        """Register all selected students for the selected course."""
        if not self.selected_students:
            notify_warning(self, "Warning", "Please select students to register")
            return
        
        course_id = self.bulk_course_combo.currentData()
        session_id = self.bulk_session_combo.currentData()
        semester_id = self.bulk_semester_combo.currentData()
        
        if not all([course_id, session_id, semester_id]):
            notify_warning(self, "Warning", "Please select course, session, and semester")
            return
        
        # Confirm bulk registration
        if not ConfirmDialog(
            "Confirm Bulk Registration",
            f"Register {len(self.selected_students)} students for this course?",
            self
        ).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = CourseRegistrationService(session)
                
                registrations = []
                for student in self.selected_students:
                    registrations.append({
                        "student_id": student["id"],
                        "course_id": course_id,
                        "session_id": session_id,
                        "semester_id": semester_id
                    })
                
                results = service.bulk_register(registrations)
                
                # Show results
                message = f"Bulk registration completed:\n\n"
                message += f" Successful: {results['success']}\n"
                message += f" Failed: {results['failed']}\n"
                
                if results['errors']:
                    message += f"\nErrors:\n"
                    for error in results['errors'][:5]:
                        message += f"  - {error}\n"
                
                notify_info(self, "Bulk Registration Results", message)
                self.clear_bulk_form()
                self.load_registrations()
                
        except Exception as e:
            notify_error(self, "Error", f"Failed to perform bulk registration: {e}")
    
    def import_bulk_csv(self):
        """Import bulk registrations from CSV."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Registrations CSV", "", "CSV Files (*.csv);;All Files (*)"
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
            
            # Import registrations
            with get_session() as session:
                service = CourseRegistrationService(session)
                results = service.import_registrations_from_csv(csv_data)
            
            # Show results
            message = f"Import completed:\n\n"
            message += f" Successful: {results['success']}\n"
            message += f" Failed: {results['failed']}\n"
            
            if results['errors']:
                message += f"\nErrors:\n"
                for error in results['errors'][:10]:
                    message += f"  - {error}\n"
            
            notify_info(self, "Import Results", message)
            self.load_registrations()
            
        except Exception as e:
            logger.error(f"Error importing CSV: {e}")
            notify_error(self, "Error", f"Failed to import CSV: {e}")
    
    def load_registrations(self):
        """Load registrations list."""
        try:
            # Get filter values
            session_text = self.list_session_combo.currentText()
            semester_text = self.list_semester_combo.currentText()
            status = self.list_status_combo.currentText()
            
            session_id = None
            semester_id = None
            
            if session_text != "All Sessions":
                # Find session ID
                with get_session() as session:
                    sessions = session.query(AcademicSession).all()
                    for sess in sessions:
                        if sess.name == session_text:
                            session_id = sess.session_id
                            break
            
            if semester_text != "All Semesters":
                # Find semester ID
                with get_session() as session:
                    semesters = session.query(Semester).all()
                    for sem in semesters:
                        if sem.name == semester_text:
                            semester_id = sem.semester_id
                            break
            
            with get_session() as session:
                service = CourseRegistrationService(session)
                
                # Get registrations based on filters
                if session_id and semester_id:
                    registrations = service.get_session_registrations(session_id, semester_id)
                else:
                    registrations = service.registration_repo.get_all()
                
                # Filter by status
                if status != "All":
                    registrations = [r for r in registrations if r.status == status]
                
                self.registrations = registrations
                self.display_registrations(registrations)
                
        except Exception as e:
            logger.error(f"Error loading registrations: {e}")
            notify_error(self, "Error", f"Failed to load registrations: {e}")
    
    def display_registrations(self, registrations):
        """Display registrations in the table."""
        data = []
        for reg in registrations:
            # Get student info
            student = None
            course = None
            session = None
            semester = None
            
            with get_session() as session:
                student = session.query(Student).filter(Student.student_id == reg.student_id).first()
                course = session.query(Course).filter(Course.course_id == reg.course_id).first()
                sess_obj = session.query(AcademicSession).filter(AcademicSession.session_id == reg.session_id).first()
                semester = session.query(Semester).filter(Semester.semester_id == reg.semester_id).first()

            data.append({
                "ID": reg.registration_id,
                "Student Number": student.student_number if student else "N/A",
                "Student Name": student.full_name if student else "N/A",
                "Course Code": course.course_code if course else "N/A",
                "Course Title": course.title if course else "N/A",
                "Session": sess_obj.name if sess_obj else "N/A",
                "Semester": semester.name if semester else "N/A",
                "Status": reg.status,
                "Date": reg.registration_date.strftime("%Y-%m-%d") if reg.registration_date else "N/A",
                "Actions": "View/Unregister"
            })
        
        self.registration_table.set_data(data)
    
    def view_registration_details(self, row: int):
        """View registration details."""
        data = self.registration_table.get_selected_row_data()
        if not data:
            return
        
        registration_id = data["ID"]
        
        try:
            with get_session() as session:
                service = CourseRegistrationService(session)
                registration = service.get_registration(registration_id)
                
                if not registration:
                    notify_warning(self, "Error", "Registration not found")
                    return
                
                # Get related data
                student = session.query(Student).filter(Student.student_id == registration.student_id).first()
                course = session.query(Course).filter(Course.course_id == registration.course_id).first()
                sess = session.query(AcademicSession).filter(AcademicSession.session_id == registration.session_id).first()
                sem = session.query(Semester).filter(Semester.semester_id == registration.semester_id).first()
                
                # Create details dialog
                dialog = QDialog(self)
                dialog.setWindowTitle("Registration Details")
                dialog.setModal(True)
                dialog.resize(500, 400)
                
                layout = QVBoxLayout(dialog)
                
                # Title
                title = QLabel("Registration Details")
                title.setProperty("heading", True)
                layout.addWidget(title)
                
                # Details
                details_text = f"""
Student: {student.full_name if student else 'N/A'} ({student.student_number if student else 'N/A'})
Course: {course.course_code if course else 'N/A'} - {course.title if course else 'N/A'}
Credits: {course.credit_units if course else 'N/A'}
Session: {sess.name if sess else 'N/A'}
Semester: {sem.name if sem else 'N/A'}
Status: {registration.status}
Registration Date: {registration.registration_date.strftime('%Y-%m-%d %H:%M:%S') if registration.registration_date else 'N/A'}
                """
                
                details_label = QLabel(details_text)
                details_label.setStyleSheet("font-family: monospace; font-size: 11pt;")
                layout.addWidget(details_label)
                
                # Close button
                close_btn = SecondaryButton("Close")
                close_btn.clicked.connect(dialog.accept)
                layout.addWidget(close_btn)
                
                dialog.exec()
                
        except Exception as e:
            notify_error(self, "Error", f"Failed to load registration details: {e}")
    
    def unregister_student(self):
        """Unregister a student from a course."""
        data = self.registration_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a registration to unregister")
            return
        
        registration_id = data["ID"]
        student_name = data["Student Name"]
        course_code = data["Course Code"]
        
        # Confirm unregistration
        if not ConfirmDialog(
            "Confirm Unregister",
            f"Are you sure you want to unregister {student_name} from {course_code}?",
            self
        ).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = CourseRegistrationService(session)
                service.unregister_student(registration_id)
                notify_info(self, "Success", "Student unregistered successfully")
                self.load_registrations()
        except Exception as e:
            notify_error(self, "Error", f"Failed to unregister student: {e}")
    
    def export_registrations(self):
        """Export registrations to CSV."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Registrations CSV", "registrations.csv", "CSV Files (*.csv);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            with get_session() as session:
                service = CourseRegistrationService(session)
                csv_data = service.export_registrations_to_csv(self.registrations)
            
            # Write CSV file
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                if csv_data:
                    writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                    writer.writeheader()
                    writer.writerows(csv_data)
            
            notify_info(self, "Success", f"Registrations exported to {file_path}")
            
        except Exception as e:
            logger.error(f"Error exporting CSV: {e}")
            notify_error(self, "Error", f"Failed to export CSV: {e}")
    
    def load_roster(self):
        """Load course roster."""
        course_id = self.roster_course_combo.currentData()
        session_id = self.roster_session_combo.currentData()
        semester_id = self.roster_semester_combo.currentData()
        
        if not all([course_id, session_id, semester_id]):
            self.roster_table.clear()
            self.roster_info.setText("Please select course, session, and semester")
            return
        
        try:
            with get_session() as session:
                service = CourseRegistrationService(session)
                roster = service.get_course_roster(course_id, session_id, semester_id)
                
                data = []
                for item in roster:
                    student = item["student"]
                    data.append({
                        "Student Number": student.student_number,
                        "Student Name": student.full_name,
                        "Email": student.user.email,
                        "Phone": student.phone or "N/A",
                        "Status": item["status"]
                    })
                
                self.roster_table.set_data(data)
                self.roster_info.setText(f"{len(roster)} students enrolled")
                
        except Exception as e:
            logger.error(f"Error loading roster: {e}")
            notify_error(self, "Error", f"Failed to load roster: {e}")
