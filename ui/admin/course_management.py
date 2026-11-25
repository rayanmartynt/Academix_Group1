"""
Course management UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout, QFileDialog,
    QTextEdit, QTabWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.courses.course_service import CourseService
from services.academic_structure.structure_service import AcademicStructureService
from database.models.course import Course
from database.models.faculty import Faculty
from database.models.department import Department
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
import logging

logger = logging.getLogger(__name__)


class CourseManagementWidget(QWidget):
    """Course management widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.courses = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)
        
        # Title
        title = QLabel("Course Management")
        title.setProperty("title", True)
        layout.addWidget(title)
        
        # Search and filter bar
        filter_layout = QHBoxLayout()
        
        # Search
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by course code or title...")
        self.search_input.textChanged.connect(self.search_courses)
        filter_layout.addWidget(self.search_input)
        
        # Faculty filter
        self.faculty_filter = QComboBox()
        self.faculty_filter.addItem("All Faculties")
        self.faculty_filter.currentTextChanged.connect(self.filter_courses)
        filter_layout.addWidget(self.faculty_filter)
        
        # Department filter
        self.department_filter = QComboBox()
        self.department_filter.addItem("All Departments")
        self.department_filter.currentTextChanged.connect(self.filter_courses)
        filter_layout.addWidget(self.department_filter)
        
        # Status filter
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All", "Active", "Inactive"])
        self.status_filter.currentTextChanged.connect(self.filter_courses)
        filter_layout.addWidget(self.status_filter)
        
        layout.addLayout(filter_layout)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        add_btn = PrimaryButton("Add Course")
        add_btn.clicked.connect(self.add_course)
        toolbar.addWidget(add_btn)
        
        edit_btn = SecondaryButton("Edit")
        edit_btn.clicked.connect(self.edit_course)
        toolbar.addWidget(edit_btn)
        
        delete_btn = DangerButton("Delete")
        delete_btn.clicked.connect(self.delete_course)
        toolbar.addWidget(delete_btn)
        
        prerequisites_btn = SecondaryButton("Prerequisites")
        prerequisites_btn.clicked.connect(self.manage_prerequisites)
        toolbar.addWidget(prerequisites_btn)
        
        performance_btn = SecondaryButton("Performance")
        performance_btn.clicked.connect(self.view_performance)
        toolbar.addWidget(performance_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_courses)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        
        # Course count
        self.count_label = QLabel("0 courses")
        toolbar.addWidget(self.count_label)
        
        layout.addLayout(toolbar)
        
        # Table
        self.course_table = DataTable()
        self.course_table.set_columns([
            "ID", "Code", "Title", "Credits", "Faculty", "Department", 
            "Programme", "Level", "Status", "Actions"
        ])
        self.course_table.row_double_clicked.connect(self.edit_course)
        layout.addWidget(self.course_table)
        
        # Load filters
        self.load_filters()
        
        # Load courses
        self.load_courses()
    
    def load_filters(self):
        """Load filter dropdowns."""
        try:
            with get_session() as session:
                # Load faculties
                faculties = session.query(Faculty).all()
                for faculty in faculties:
                    self.faculty_filter.addItem(f"{faculty.faculty_id} - {faculty.name}")
                
                # Load departments
                departments = session.query(Department).all()
                for dept in departments:
                    self.department_filter.addItem(f"{dept.department_id} - {dept.name}")
        except Exception as e:
            logger.error(f"Error loading filters: {e}")
    
    def load_courses(self):
        """Load all courses."""
        try:
            with get_session() as session:
                service = CourseService(session)
                self.courses = service.get_all_courses()
                self.display_courses(self.courses)
        except Exception as e:
            logger.error(f"Error loading courses: {e}")
            notify_error(self, "Error", f"Failed to load courses: {e}")
    
    def display_courses(self, courses):
        """Display courses in the table."""
        data = []
        for course in courses:
            # Get faculty name
            faculty_name = "N/A"
            if course.faculty_id:
                with get_session() as session:
                    faculty = session.query(Faculty).filter(Faculty.faculty_id == course.faculty_id).first()
                    if faculty:
                        faculty_name = faculty.name
            
            # Get department name
            dept_name = "N/A"
            if course.department_id:
                with get_session() as session:
                    dept = session.query(Department).filter(Department.department_id == course.department_id).first()
                    if dept:
                        dept_name = dept.name
            
            # Get programme name
            prog_name = "N/A"
            if course.programme_id:
                with get_session() as session:
                    prog = session.query(Programme).filter(Programme.programme_id == course.programme_id).first()
                    if prog:
                        prog_name = prog.name
            
            # Get level name
            level_name = "N/A"
            if course.level_id:
                with get_session() as session:
                    level = session.query(AcademicLevel).filter(AcademicLevel.level_id == course.level_id).first()
                    if level:
                        level_name = level.name
            
            data.append({
                "ID": course.course_id,
                "Code": course.course_code,
                "Title": course.title,
                "Credits": course.credit_units,
                "Faculty": faculty_name,
                "Department": dept_name,
                "Programme": prog_name,
                "Level": level_name,
                "Status": course.status,
                "Actions": "Edit/Delete/Prerequisites"
            })
        
        self.course_table.set_data(data)
        self.count_label.setText(f"{len(courses)} courses")
    
    def search_courses(self):
        """Search courses."""
        query = self.search_input.text().strip()
        if not query:
            self.load_courses()
            return
        
        try:
            with get_session() as session:
                service = CourseService(session)
                courses = service.search_courses(query)
                self.display_courses(courses)
        except Exception as e:
            logger.error(f"Error searching courses: {e}")
    
    def filter_courses(self):
        """Filter courses by criteria."""
        faculty_text = self.faculty_filter.currentText()
        dept_text = self.department_filter.currentText()
        status = self.status_filter.currentText()
        
        try:
            with get_session() as session:
                service = CourseService(session)
                
                filters = {}
                if faculty_text != "All Faculties":
                    faculty_id = int(faculty_text.split(" - ")[0])
                    filters["faculty_id"] = faculty_id
                
                if dept_text != "All Departments":
                    dept_id = int(dept_text.split(" - ")[0])
                    filters["department_id"] = dept_id
                
                if status != "All":
                    filters["status"] = status
                
                courses = service.filter_courses(**filters)
                self.display_courses(courses)
        except Exception as e:
            logger.error(f"Error filtering courses: {e}")
    
    def add_course(self):
        """Add a new course."""
        # Get dropdown data
        try:
            with get_session() as session:
                faculties = session.query(Faculty).all()
                departments = session.query(Department).all()
                programmes = session.query(Programme).all()
                levels = session.query(AcademicLevel).all()
        except Exception as e:
            notify_error(self, "Error", f"Failed to load data: {e}")
            return
        
        dialog = FormDialog("Add Course", {
            "course_code": "Course Code",
            "title": "Course Title",
            "description": "Description",
            "credit_units": "Credit Units",
            "faculty_id": "Faculty",
            "department_id": "Department",
            "programme_id": "Programme",
            "level_id": "Level",
            "status": "Status"
        }, self)
        
        # Set dropdowns
        dialog.set_combo("faculty_id", ["Select Faculty"] + [f"{f.faculty_id} - {f.name}" for f in faculties])
        dialog.set_combo("department_id", ["Select Department"] + [f"{d.department_id} - {d.name}" for d in departments])
        dialog.set_combo("programme_id", ["Select Programme"] + [f"{p.programme_id} - {p.name}" for p in programmes])
        dialog.set_combo("level_id", ["Select Level"] + [f"{l.level_id} - {l.name}" for l in levels])
        dialog.set_combo("status", ["Active", "Inactive"], "Active")
        
        # Set credit units as number
        dialog.fields["credit_units"].setValidator(QIntValidator())
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                # Extract IDs from dropdowns
                if data["faculty_id"] != "Select Faculty":
                    data["faculty_id"] = int(data["faculty_id"].split(" - ")[0])
                else:
                    data["faculty_id"] = None
                
                if data["department_id"] != "Select Department":
                    data["department_id"] = int(data["department_id"].split(" - ")[0])
                else:
                    data["department_id"] = None
                
                if data["programme_id"] != "Select Programme":
                    data["programme_id"] = int(data["programme_id"].split(" - ")[0])
                else:
                    data["programme_id"] = None
                
                if data["level_id"] != "Select Level":
                    data["level_id"] = int(data["level_id"].split(" - ")[0])
                else:
                    data["level_id"] = None
                
                data["credit_units"] = int(data["credit_units"])
                
                with get_session() as session:
                    service = CourseService(session)
                    service.create_course(data)
                    notify_info(self, "Success", "Course created successfully")
                    self.load_courses()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create course: {e}")
    
    def edit_course(self, row: int = None):
        """Edit a course."""
        data = self.course_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a course to edit")
            return
        
        course_id = data["ID"]
        
        try:
            with get_session() as session:
                course = session.query(Course).filter(Course.course_id == course_id).first()
                if not course:
                    notify_warning(self, "Error", "Course not found")
                    return
                
                # Get dropdown data
                faculties = session.query(Faculty).all()
                departments = session.query(Department).all()
                programmes = session.query(Programme).all()
                levels = session.query(AcademicLevel).all()
                
                dialog = FormDialog("Edit Course", {
                    "course_code": "Course Code",
                    "title": "Course Title",
                    "description": "Description",
                    "credit_units": "Credit Units",
                    "faculty_id": "Faculty",
                    "department_id": "Department",
                    "programme_id": "Programme",
                    "level_id": "Level",
                    "status": "Status"
                }, self)
                
                # Pre-fill form
                dialog.fields["course_code"].setText(course.course_code)
                dialog.fields["title"].setText(course.title)
                dialog.fields["description"].setText(course.description or "")
                dialog.fields["credit_units"].setText(str(course.credit_units))
                
                # Set dropdowns
                def _cur(items, match_id, id_attr):
                    return next((f"{getattr(i, id_attr)} - {getattr(i, 'name')}" for i in items
                                 if getattr(i, id_attr) == match_id), None)
                dialog.set_combo("faculty_id",
                    ["Select Faculty"] + [f"{f.faculty_id} - {f.name}" for f in faculties],
                    _cur(faculties, course.faculty_id, "faculty_id"))
                dialog.set_combo("department_id",
                    ["Select Department"] + [f"{d.department_id} - {d.name}" for d in departments],
                    _cur(departments, course.department_id, "department_id"))
                dialog.set_combo("programme_id",
                    ["Select Programme"] + [f"{p.programme_id} - {p.name}" for p in programmes],
                    _cur(programmes, course.programme_id, "programme_id"))
                dialog.set_combo("level_id",
                    ["Select Level"] + [f"{l.level_id} - {l.name}" for l in levels],
                    _cur(levels, course.level_id, "level_id"))
                dialog.set_combo("status", ["Active", "Inactive"], course.status)
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    
                    # Extract IDs from dropdowns
                    if update_data["faculty_id"] != "Select Faculty":
                        update_data["faculty_id"] = int(update_data["faculty_id"].split(" - ")[0])
                    else:
                        update_data["faculty_id"] = None
                    
                    if update_data["department_id"] != "Select Department":
                        update_data["department_id"] = int(update_data["department_id"].split(" - ")[0])
                    else:
                        update_data["department_id"] = None
                    
                    if update_data["programme_id"] != "Select Programme":
                        update_data["programme_id"] = int(update_data["programme_id"].split(" - ")[0])
                    else:
                        update_data["programme_id"] = None
                    
                    if update_data["level_id"] != "Select Level":
                        update_data["level_id"] = int(update_data["level_id"].split(" - ")[0])
                    else:
                        update_data["level_id"] = None
                    
                    update_data["credit_units"] = int(update_data["credit_units"])
                    
                    service = CourseService(session)
                    service.update_course(course_id, update_data)
                    notify_info(self, "Success", "Course updated successfully")
                    self.load_courses()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update course: {e}")
    
    def delete_course(self):
        """Delete a course."""
        data = self.course_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a course to delete")
            return
        
        course_id = data["ID"]
        course_name = data["Title"]
        
        # Confirm deletion
        if not ConfirmDialog("Confirm Delete", f"Are you sure you want to delete course '{course_name}'? This will set its status to Inactive.", self).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = CourseService(session)
                service.delete_course(course_id)
                notify_info(self, "Success", "Course deleted successfully")
                self.load_courses()
        except Exception as e:
            notify_error(self, "Error", f"Failed to delete course: {e}")
    
    def manage_prerequisites(self):
        """Manage course prerequisites."""
        data = self.course_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a course to manage prerequisites")
            return
        
        course_id = data["ID"]
        course_code = data["Code"]
        
        # Create prerequisites dialog
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Manage Prerequisites - {course_code}")
        dialog.setModal(True)
        dialog.resize(600, 400)
        
        layout = QVBoxLayout(dialog)
        
        # Title
        title = QLabel(f"Prerequisites for {course_code}")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Current prerequisites
        prereq_label = QLabel("Current Prerequisites:")
        layout.addWidget(prereq_label)
        
        prereq_table = DataTable()
        prereq_table.set_columns(["Course Code", "Title", "Credits", "Actions"])
        layout.addWidget(prereq_table)
        
        # Add prerequisite section
        add_layout = QHBoxLayout()
        
        course_combo = QComboBox()
        course_combo.setPlaceholderText("Select prerequisite course")
        add_layout.addWidget(course_combo)
        
        add_btn = PrimaryButton("Add")
        add_layout.addWidget(add_btn)
        
        layout.addLayout(add_layout)
        
        # Load courses for dropdown
        try:
            with get_session() as session:
                service = CourseService(session)
                all_courses = service.get_all_courses()
                
                # Load current prerequisites
                prerequisites = service.get_prerequisites(course_id)
                prereq_data = []
                for prereq in prerequisites:
                    prereq_data.append({
                        "Course Code": prereq.course_code,
                        "Title": prereq.title,
                        "Credits": prereq.credit_units,
                        "Actions": "Remove"
                    })
                prereq_table.set_data(prereq_data)
                
                # Load all courses except current
                for course in all_courses:
                    if course.course_id != course_id:
                        course_combo.addItem(f"{course.course_code} - {course.title}")
        except Exception as e:
            notify_error(self, "Error", f"Failed to load prerequisites: {e}")
            return
        
        # Add prerequisite button handler
        def add_prerequisite():
            selected = course_combo.currentText()
            if not selected:
                notify_warning(self, "Warning", "Please select a prerequisite course")
                return
            
            # Extract course ID from selection
            course_text = selected.split(" - ")[0]
            prereq_code = course_text
            
            try:
                with get_session() as session:
                    service = CourseService(session)
                    # Find course by code
                    prereq_course = service.get_course_by_code(prereq_code)
                    if not prereq_course:
                        notify_warning(self, "Error", "Prerequisite course not found")
                        return
                    
                    service.add_prerequisite(course_id, prereq_course.course_id)
                    notify_info(self, "Success", "Prerequisite added successfully")
                    dialog.accept()  # Close and refresh
            except Exception as e:
                notify_error(self, "Error", f"Failed to add prerequisite: {e}")
        
        add_btn.clicked.connect(add_prerequisite)
        
        # Close button
        close_btn = SecondaryButton("Close")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        dialog.exec()
        self.load_courses()  # Refresh
    
    def view_performance(self):
        """View course performance statistics."""
        data = self.course_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select a course to view performance")
            return
        
        course_id = data["ID"]
        course_code = data["Code"]
        
        try:
            with get_session() as session:
                service = CourseService(session)
                performance = service.get_course_performance(course_id)
            
            # Create performance dialog
            dialog = QDialog(self)
            dialog.setWindowTitle(f"Course Performance - {course_code}")
            dialog.setModal(True)
            dialog.resize(500, 400)
            
            layout = QVBoxLayout(dialog)
            
            # Title
            title = QLabel(f"Performance Statistics for {course_code}")
            title.setProperty("heading", True)
            layout.addWidget(title)
            
            # Statistics
            stats_text = f"""
Total Registrations: {performance['total_registrations']}
Total Results: {performance['total_results']}
Passed: {performance['passed']}
Failed: {performance['failed']}
Pass Rate: {performance['pass_rate']:.1f}%
Fail Rate: {performance['fail_rate']:.1f}%
Average GPA: {performance['average_gpa']:.2f}
Total Credit Units: {performance['total_credit_units']}
            """
            
            stats_label = QLabel(stats_text)
            stats_label.setStyleSheet("font-family: monospace; font-size: 12pt;")
            layout.addWidget(stats_label)
            
            # Grade distribution
            grade_label = QLabel("Grade Distribution:")
            layout.addWidget(grade_label)
            
            grade_table = DataTable()
            grade_table.set_columns(["Grade", "Count", "Percentage"])
            
            grade_data = []
            total = performance['total_results']
            for grade, count in sorted(performance['grade_distribution'].items()):
                percentage = (count / total * 100) if total > 0 else 0
                grade_data.append({
                    "Grade": grade,
                    "Count": count,
                    "Percentage": f"{percentage:.1f}%"
                })
            
            grade_table.set_data(grade_data)
            layout.addWidget(grade_table)
            
            # Close button
            close_btn = SecondaryButton("Close")
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn)
            
            dialog.exec()
            
        except Exception as e:
            notify_error(self, "Error", f"Failed to load performance data: {e}")


# Import QIntValidator
from PyQt6.QtGui import QIntValidator
from ui.shared.components.notifications import notify_info, notify_warning, notify_error
