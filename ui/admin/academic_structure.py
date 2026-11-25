"""
Academic structure management UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout, QDateEdit,
    QTabWidget, QGroupBox
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.academic_structure.structure_service import AcademicStructureService
from database.models.faculty import Faculty
from database.models.institution import Institution
from database.models.department import Department
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.lecturer import Lecturer
from database.models.lecturer_assignment import LecturerCourseAssignment
from database.models.course import Course
from database.models.user import User
from services.lecturers.lecturer_service import LecturerService
import logging

logger = logging.getLogger(__name__)


class AcademicStructureWidget(QWidget):
    """Academic structure management widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)
        
        # Title
        title = QLabel("Academic Structure Management")
        title.setProperty("title", True)
        layout.addWidget(title)
        
        # Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Create tabs
        self.create_faculty_tab()
        # Departments are auto-managed per faculty (hidden tab)
        self.create_programme_tab()
        self.create_level_tab()
        # Sessions are auto-managed (hidden tab)
        self.create_semester_tab()
        self.create_assignment_tab()
        
        # Load data
        self.load_all_data()
    
    def create_faculty_tab(self):
        """Create faculty management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Toolbar
        toolbar = QHBoxLayout()
        add_btn = PrimaryButton("Add Faculty")
        add_btn.clicked.connect(self.add_faculty)
        toolbar.addWidget(add_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_faculties)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Table
        self.faculty_table = DataTable()
        self.faculty_table.set_columns(["ID", "Code", "Name", "Dean", "Actions"])
        self.faculty_table.row_double_clicked.connect(self.edit_faculty)
        layout.addWidget(self.faculty_table)
        
        self.tabs.addTab(tab, "Faculties")
    
    def create_department_tab(self):
        """Create department management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Toolbar
        toolbar = QHBoxLayout()
        add_btn = PrimaryButton("Add Department")
        add_btn.clicked.connect(self.add_department)
        toolbar.addWidget(add_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_departments)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Table
        self.department_table = DataTable()
        self.department_table.set_columns(["ID", "Code", "Name", "Faculty", "Actions"])
        self.department_table.row_double_clicked.connect(self.edit_department)
        layout.addWidget(self.department_table)
        
        self.tabs.addTab(tab, "Departments")
    
    def create_programme_tab(self):
        """Create programme management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Toolbar
        toolbar = QHBoxLayout()
        add_btn = PrimaryButton("Add Programme")
        add_btn.clicked.connect(self.add_programme)
        toolbar.addWidget(add_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_programmes)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Table
        self.programme_table = DataTable()
        self.programme_table.set_columns(["ID", "Code", "Name", "Department", "Duration", "Actions"])
        self.programme_table.row_double_clicked.connect(self.edit_programme)
        layout.addWidget(self.programme_table)
        
        self.tabs.addTab(tab, "Programmes")
    
    def create_level_tab(self):
        """Create academic level management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Toolbar
        toolbar = QHBoxLayout()
        add_btn = PrimaryButton("Add Level")
        add_btn.clicked.connect(self.add_level)
        toolbar.addWidget(add_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_levels)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Table
        self.level_table = DataTable()
        self.level_table.set_columns(["ID", "Level", "Name", "Programme", "Actions"])
        self.level_table.row_double_clicked.connect(self.edit_level)
        layout.addWidget(self.level_table)
        
        self.tabs.addTab(tab, "Academic Levels")
    
    def create_session_tab(self):
        """Create academic session management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Toolbar
        toolbar = QHBoxLayout()
        add_btn = PrimaryButton("Add Session")
        add_btn.clicked.connect(self.add_session)
        toolbar.addWidget(add_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_sessions)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Table
        self.session_table = DataTable()
        self.session_table.set_columns(["ID", "Name", "Start Date", "End Date", "Current", "Actions"])
        self.session_table.row_double_clicked.connect(self.edit_session)
        layout.addWidget(self.session_table)
        
        self.tabs.addTab(tab, "Academic Sessions")
    
    def create_semester_tab(self):
        """Create semester management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Toolbar
        toolbar = QHBoxLayout()
        add_btn = PrimaryButton("Add Semester")
        add_btn.clicked.connect(self.add_semester)
        toolbar.addWidget(add_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_semesters)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        layout.addLayout(toolbar)
        
        # Table
        self.semester_table = DataTable()
        self.semester_table.set_columns(["ID", "Name", "Number", "Session", "Start Date", "End Date", "Current", "Actions"])
        self.semester_table.row_double_clicked.connect(self.edit_semester)
        layout.addWidget(self.semester_table)
        
        self.tabs.addTab(tab, "Semesters")
    
    def load_all_data(self):
        """Load all data."""
        self.load_faculties()
        self.load_programmes()
        self.load_levels()
        self.load_semesters()
        self.load_assignments()
    
    def load_faculties(self):
        """Load faculties."""
        try:
            with get_session() as session:
                service = AcademicStructureService(session)
                faculties = service.get_all_faculties()
                
                data = []
                for faculty in faculties:
                    data.append({
                        "ID": faculty.faculty_id,
                        "Code": faculty.code,
                        "Name": faculty.name,
                        "Dean": faculty.dean.full_name if faculty.dean else "N/A",
                        "Actions": "Edit/Delete"
                    })
                
                self.faculty_table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading faculties: {e}")
            notify_error(self, "Error", f"Failed to load faculties: {e}")
    
    def load_departments(self):
        """Load departments."""
        try:
            with get_session() as session:
                service = AcademicStructureService(session)
                departments = session.query(Department).all()
                
                data = []
                for dept in departments:
                    faculty = session.query(Faculty).filter(Faculty.faculty_id == dept.faculty_id).first()
                    data.append({
                        "ID": dept.department_id,
                        "Code": dept.code,
                        "Name": dept.name,
                        "Faculty": faculty.name if faculty else "N/A",
                        "Actions": "Edit/Delete"
                    })
                
                self.department_table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading departments: {e}")
            notify_error(self, "Error", f"Failed to load departments: {e}")
    
    def load_programmes(self):
        """Load programmes."""
        try:
            with get_session() as session:
                programmes = session.query(Programme).all()
                
                data = []
                for prog in programmes:
                    dept = session.query(Department).filter(Department.department_id == prog.department_id).first()
                    data.append({
                        "ID": prog.programme_id,
                        "Code": prog.code,
                        "Name": prog.name,
                        "Department": dept.name if dept else "N/A",
                        "Duration": f"{prog.duration_years} years",
                        "Actions": "Edit/Delete"
                    })
                
                self.programme_table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading programmes: {e}")
            notify_error(self, "Error", f"Failed to load programmes: {e}")
    
    def load_levels(self):
        """Load academic levels."""
        try:
            with get_session() as session:
                levels = session.query(AcademicLevel).all()
                
                data = []
                for level in levels:
                    prog = session.query(Programme).filter(Programme.programme_id == level.programme_id).first()
                    data.append({
                        "ID": level.level_id,
                        "Level": str(level.level_number),
                        "Name": level.name,
                        "Programme": prog.name if prog else "N/A",
                        "Actions": "Edit/Delete"
                    })
                
                self.level_table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading levels: {e}")
            notify_error(self, "Error", f"Failed to load levels: {e}")
    
    def load_sessions(self):
        """Load academic sessions."""
        try:
            with get_session() as session:
                sessions = session.query(AcademicSession).all()
                
                data = []
                for sess in sessions:
                    data.append({
                        "ID": sess.session_id,
                        "Name": sess.name,
                        "Start Date": sess.start_date.strftime("%Y-%m-%d") if sess.start_date else "N/A",
                        "End Date": sess.end_date.strftime("%Y-%m-%d") if sess.end_date else "N/A",
                        "Current": "Yes" if sess.is_current else "No",
                        "Actions": "Edit/Delete/Set Current"
                    })
                
                self.session_table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading sessions: {e}")
            notify_error(self, "Error", f"Failed to load sessions: {e}")
    
    def load_semesters(self):
        """Load semesters."""
        try:
            with get_session() as session:
                semesters = session.query(Semester).all()
                
                data = []
                for sem in semesters:
                    sess = session.query(AcademicSession).filter(AcademicSession.session_id == sem.session_id).first()
                    data.append({
                        "ID": sem.semester_id,
                        "Name": sem.name,
                        "Number": str(sem.number),
                        "Session": sess.name if sess else "N/A",
                        "Start Date": sem.start_date.strftime("%Y-%m-%d") if sem.start_date else "N/A",
                        "End Date": sem.end_date.strftime("%Y-%m-%d") if sem.end_date else "N/A",
                        "Current": "Yes" if sem.is_current else "No",
                        "Actions": "Edit/Delete/Set Current"
                    })
                
                self.semester_table.set_data(data)
        except Exception as e:
            logger.error(f"Error loading semesters: {e}")
            notify_error(self, "Error", f"Failed to load semesters: {e}")
    
    def add_faculty(self):
        """Add a new faculty."""
        dialog = FormDialog("Add Faculty", {
            "code": "Faculty Code",
            "name": "Faculty Name",
            "institution_id": "Institution"
        }, self)
        with get_session() as s:
            insts = s.query(Institution).all()
        dialog.set_combo("institution_id",
                         [f"{i.institution_id} - {i.name}" for i in insts])

        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                if " - " in str(data.get("institution_id", "")):
                    data["institution_id"] = int(str(data["institution_id"]).split(" - ")[0])
                with get_session() as session:
                    service = AcademicStructureService(session)
                    faculty = service.create_faculty(data)
                    # Auto-create a default department under the faculty
                    session.add(Department(
                        faculty_id=faculty.faculty_id,
                        code="GEN", name="General"))
                    session.commit()
                    notify_info(self, "Success", "Faculty created successfully")
                    self.load_faculties()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create faculty: {e}")
    
    def edit_faculty(self, row: int):
        """Edit a faculty."""
        data = self.faculty_table.get_selected_row_data()
        if not data:
            return
        
        faculty_id = data["ID"]
        
        try:
            with get_session() as session:
                faculty = session.query(Faculty).filter(Faculty.faculty_id == faculty_id).first()
                if not faculty:
                    notify_warning(self, "Error", "Faculty not found")
                    return
                
                dialog = FormDialog("Edit Faculty", {
                    "code": "Faculty Code",
                    "name": "Faculty Name"
                }, self)
                
                # Pre-fill form
                dialog.fields["code"].setText(faculty.code)
                dialog.fields["name"].setText(faculty.name)
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    service = AcademicStructureService(session)
                    service.update_faculty(faculty_id, update_data)
                    notify_info(self, "Success", "Faculty updated successfully")
                    self.load_faculties()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update faculty: {e}")
    
    def add_department(self):
        """Add a new department."""
        # Get faculties for dropdown
        try:
            with get_session() as session:
                faculties = session.query(Faculty).all()
                faculty_items = [f"{f.code} - {f.name}" for f in faculties]
        except Exception as e:
            notify_error(self, "Error", f"Failed to load faculties: {e}")
            return
        
        dialog = FormDialog("Add Department", {
            "code": "Department Code",
            "name": "Department Name",
            "faculty_id": "Faculty"
        }, self)
        
        # Set faculty dropdown
        dialog.set_combo("faculty_id", [f"{f.faculty_id} - {f.name}" for f in faculties])
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                # Extract faculty_id from selection
                faculty_text = data["faculty_id"]
                faculty_id = int(faculty_text.split(" - ")[0])
                data["faculty_id"] = faculty_id
                
                with get_session() as session:
                    service = AcademicStructureService(session)
                    service.create_department(data)
                    notify_info(self, "Success", "Department created successfully")
                    self.load_departments()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create department: {e}")
    
    def edit_department(self, row: int):
        """Edit a department."""
        data = self.department_table.get_selected_row_data()
        if not data:
            return
        
        department_id = data["ID"]
        
        try:
            with get_session() as session:
                dept = session.query(Department).filter(Department.department_id == department_id).first()
                if not dept:
                    notify_warning(self, "Error", "Department not found")
                    return
                
                dialog = FormDialog("Edit Department", {
                    "code": "Department Code",
                    "name": "Department Name"
                }, self)
                
                # Pre-fill form
                dialog.fields["code"].setText(dept.code)
                dialog.fields["name"].setText(dept.name)
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    service = AcademicStructureService(session)
                    service.update_department(department_id, update_data)
                    notify_info(self, "Success", "Department updated successfully")
                    self.load_departments()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update department: {e}")
    
    def add_programme(self):
        """Add a new programme under a faculty (department auto-resolved)."""
        try:
            with get_session() as session:
                faculties = session.query(Faculty).all()
        except Exception as e:
            notify_error(self, "Error", f"Failed to load faculties: {e}")
            return

        dialog = FormDialog("Add Programme", {
            "code": "Programme Code",
            "name": "Programme Name",
            "faculty_id": "Faculty",
            "duration_years": "Duration (Years)"
        }, self)

        dialog.set_combo("faculty_id",
                         [f"{f.faculty_id} - {f.name}" for f in faculties])
        dialog.fields["duration_years"].setValidator(QIntValidator())

        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                faculty_id = int(str(data.pop("faculty_id")).split(" - ")[0])
                data["duration_years"] = int(data["duration_years"])

                with get_session() as session:
                    # Resolve (or create) the faculty's default department
                    dept = session.query(Department).filter(
                        Department.faculty_id == faculty_id).first()
                    if not dept:
                        dept = Department(faculty_id=faculty_id,
                                          code="GEN", name="General")
                        session.add(dept)
                        session.flush()
                    data["department_id"] = dept.department_id
                    service = AcademicStructureService(session)
                    service.create_programme(data)
                    notify_info(self, "Success", "Programme created successfully")
                    self.load_programmes()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create programme: {e}")
    
    def edit_programme(self, row: int):
        """Edit a programme."""
        data = self.programme_table.get_selected_row_data()
        if not data:
            return
        
        programme_id = data["ID"]
        
        try:
            with get_session() as session:
                prog = session.query(Programme).filter(Programme.programme_id == programme_id).first()
                if not prog:
                    notify_warning(self, "Error", "Programme not found")
                    return
                
                dialog = FormDialog("Edit Programme", {
                    "code": "Programme Code",
                    "name": "Programme Name",
                    "duration_years": "Duration (Years)"
                }, self)
                
                # Pre-fill form
                dialog.fields["code"].setText(prog.code)
                dialog.fields["name"].setText(prog.name)
                dialog.fields["duration_years"].setText(str(prog.duration_years))
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    update_data["duration_years"] = int(update_data["duration_years"])
                    service = AcademicStructureService(session)
                    service.update_programme(programme_id, update_data)
                    notify_info(self, "Success", "Programme updated successfully")
                    self.load_programmes()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update programme: {e}")
    
    def add_level(self):
        """Add a new academic level."""
        # Get programmes for dropdown
        try:
            with get_session() as session:
                programmes = session.query(Programme).all()
        except Exception as e:
            notify_error(self, "Error", f"Failed to load programmes: {e}")
            return
        
        dialog = FormDialog("Add Academic Level", {
            "level_number": "Level Number (e.g., 100, 200)",
            "name": "Level Name (e.g., Year 1)",
            "programme_id": "Programme"
        }, self)
        
        # Set programme dropdown
        dialog.set_combo("programme_id", [f"{p.programme_id} - {p.name}" for p in programmes])
        
        # Set level number as number
        dialog.fields["level_number"].setValidator(QIntValidator())
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                # Extract programme_id from selection
                prog_text = data["programme_id"]
                prog_id = int(prog_text.split(" - ")[0])
                data["programme_id"] = prog_id
                data["level_number"] = int(data["level_number"])
                
                with get_session() as session:
                    service = AcademicStructureService(session)
                    service.create_level(data)
                    notify_info(self, "Success", "Academic level created successfully")
                    self.load_levels()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create level: {e}")
    
    def edit_level(self, row: int):
        """Edit an academic level."""
        data = self.level_table.get_selected_row_data()
        if not data:
            return
        
        level_id = data["ID"]
        
        try:
            with get_session() as session:
                level = session.query(AcademicLevel).filter(AcademicLevel.level_id == level_id).first()
                if not level:
                    notify_warning(self, "Error", "Level not found")
                    return
                
                dialog = FormDialog("Edit Academic Level", {
                    "level_number": "Level Number",
                    "name": "Level Name"
                }, self)
                
                # Pre-fill form
                dialog.fields["level_number"].setText(str(level.level_number))
                dialog.fields["name"].setText(level.name)
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    update_data["level_number"] = int(update_data["level_number"])
                    service = AcademicStructureService(session)
                    service.update_level(level_id, update_data)
                    notify_info(self, "Success", "Level updated successfully")
                    self.load_levels()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update level: {e}")
    
    def add_session(self):
        """Add a new academic session."""
        dialog = FormDialog("Add Academic Session", {
            "name": "Session Name (e.g., 2025/2026)",
            "start_date": "Start Date",
            "end_date": "End Date",
            "institution_id": "Institution ID"
        }, self)
        
        # Set date fields
        dialog.fields["start_date"].setPlaceholderText("YYYY-MM-DD")
        dialog.fields["end_date"].setPlaceholderText("YYYY-MM-DD")
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                # Parse dates
                from datetime import datetime
                if data["start_date"]:
                    data["start_date"] = datetime.strptime(data["start_date"], "%Y-%m-%d").date()
                if data["end_date"]:
                    data["end_date"] = datetime.strptime(data["end_date"], "%Y-%m-%d").date()
                data["institution_id"] = int(data["institution_id"])
                
                with get_session() as session:
                    service = AcademicStructureService(session)
                    service.create_session(data)
                    notify_info(self, "Success", "Academic session created successfully")
                    self.load_sessions()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create session: {e}")
    
    def edit_session(self, row: int):
        """Edit an academic session."""
        data = self.session_table.get_selected_row_data()
        if not data:
            return
        
        session_id = data["ID"]
        
        try:
            with get_session() as session:
                sess = session.query(AcademicSession).filter(AcademicSession.session_id == session_id).first()
                if not sess:
                    notify_warning(self, "Error", "Session not found")
                    return
                
                dialog = FormDialog("Edit Academic Session", {
                    "name": "Session Name",
                    "start_date": "Start Date",
                    "end_date": "End Date"
                }, self)
                
                # Pre-fill form
                dialog.fields["name"].setText(sess.name)
                if sess.start_date:
                    dialog.fields["start_date"].setText(sess.start_date.strftime("%Y-%m-%d"))
                if sess.end_date:
                    dialog.fields["end_date"].setText(sess.end_date.strftime("%Y-%m-%d"))
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    # Parse dates
                    from datetime import datetime
                    if update_data["start_date"]:
                        update_data["start_date"] = datetime.strptime(update_data["start_date"], "%Y-%m-%d").date()
                    if update_data["end_date"]:
                        update_data["end_date"] = datetime.strptime(update_data["end_date"], "%Y-%m-%d").date()
                    
                    service = AcademicStructureService(session)
                    service.update_session(session_id, update_data)
                    notify_info(self, "Success", "Session updated successfully")
                    self.load_sessions()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update session: {e}")
    
    def add_semester(self):
        """Add a new semester."""
        # Get sessions for dropdown
        try:
            with get_session() as session:
                sessions = session.query(AcademicSession).all()
        except Exception as e:
            notify_error(self, "Error", f"Failed to load sessions: {e}")
            return
        
        dialog = FormDialog("Add Semester", {
            "name": "Semester Name (e.g., First, Second)",
            "number": "Semester Number",
            "session_id": "Academic Session",
            "start_date": "Start Date",
            "end_date": "End Date"
        }, self)
        
        # Set session dropdown
        dialog.set_combo("session_id", [f"{s.session_id} - {s.name}" for s in sessions])
        
        # Set number as number
        dialog.fields["number"].setValidator(QIntValidator())
        
        # Set date fields
        dialog.fields["start_date"].setPlaceholderText("YYYY-MM-DD")
        dialog.fields["end_date"].setPlaceholderText("YYYY-MM-DD")
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                # Extract session_id from selection
                sess_text = data["session_id"]
                sess_id = int(sess_text.split(" - ")[0])
                data["session_id"] = sess_id
                data["number"] = int(data["number"])
                
                # Parse dates
                from datetime import datetime
                if data["start_date"]:
                    data["start_date"] = datetime.strptime(data["start_date"], "%Y-%m-%d").date()
                if data["end_date"]:
                    data["end_date"] = datetime.strptime(data["end_date"], "%Y-%m-%d").date()
                
                with get_session() as session:
                    service = AcademicStructureService(session)
                    service.create_semester(data)
                    notify_info(self, "Success", "Semester created successfully")
                    self.load_semesters()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create semester: {e}")
    
    def edit_semester(self, row: int):
        """Edit a semester."""
        data = self.semester_table.get_selected_row_data()
        if not data:
            return
        
        semester_id = data["ID"]
        
        try:
            with get_session() as session:
                sem = session.query(Semester).filter(Semester.semester_id == semester_id).first()
                if not sem:
                    notify_warning(self, "Error", "Semester not found")
                    return
                
                dialog = FormDialog("Edit Semester", {
                    "name": "Semester Name",
                    "number": "Semester Number",
                    "start_date": "Start Date",
                    "end_date": "End Date"
                }, self)
                
                # Pre-fill form
                dialog.fields["name"].setText(sem.name)
                dialog.fields["number"].setText(str(sem.number))
                if sem.start_date:
                    dialog.fields["start_date"].setText(sem.start_date.strftime("%Y-%m-%d"))
                if sem.end_date:
                    dialog.fields["end_date"].setText(sem.end_date.strftime("%Y-%m-%d"))
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    update_data["number"] = int(update_data["number"])
                    
                    # Parse dates
                    from datetime import datetime
                    if update_data["start_date"]:
                        update_data["start_date"] = datetime.strptime(update_data["start_date"], "%Y-%m-%d").date()
                    if update_data["end_date"]:
                        update_data["end_date"] = datetime.strptime(update_data["end_date"], "%Y-%m-%d").date()
                    
                    service = AcademicStructureService(session)
                    service.update_semester(semester_id, update_data)
                    notify_info(self, "Success", "Semester updated successfully")
                    self.load_semesters()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update semester: {e}")


    def create_assignment_tab(self):
        """Create lecturer-course assignment tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG,
                                Theme.SPACING_LG, Theme.SPACING_LG)

        title = QLabel("Lecturer Course Assignments")
        title.setProperty("heading", True)
        layout.addWidget(title)

        form = QHBoxLayout()
        self.assign_lecturer_combo = QComboBox()
        self.assign_course_combo = QComboBox()
        self.assign_session_combo = QComboBox()
        self.assign_semester_combo = QComboBox()
        for label, combo in [("Lecturer:", self.assign_lecturer_combo),
                             ("Course:", self.assign_course_combo),
                             ("Session:", self.assign_session_combo),
                             ("Semester:", self.assign_semester_combo)]:
            form.addWidget(QLabel(label))
            combo.setMinimumWidth(180)
            form.addWidget(combo)
        layout.addLayout(form)

        btn_layout = QHBoxLayout()
        assign_btn = PrimaryButton("Assign Course")
        assign_btn.clicked.connect(self.assign_course)
        btn_layout.addWidget(assign_btn)
        remove_btn = DangerButton("Remove Selected")
        remove_btn.clicked.connect(self.remove_assignment)
        btn_layout.addWidget(remove_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.assignment_table = DataTable()
        self.assignment_table.set_columns([
            "ID", "Lecturer", "Staff #", "Course", "Title", "Session", "Semester"
        ])
        layout.addWidget(self.assignment_table)

        self.tabs.addTab(tab, "Lecturer Assignments")

    def load_assignments(self):
        """Load lecturers, courses, sessions, semesters and assignments."""
        try:
            with get_session() as session:
                lecturers = session.query(Lecturer).all()
                courses = session.query(Course).filter(Course.status == "Active").all()
                sessions = session.query(AcademicSession).all()
                semesters = session.query(Semester).all()
                assignments = session.query(LecturerCourseAssignment).all()

                self.assign_lecturer_combo.clear()
                for l in lecturers:
                    self.assign_lecturer_combo.addItem(
                        f"{l.first_name} {l.last_name} ({l.staff_number})", l.lecturer_id)
                self.assign_course_combo.clear()
                for c in courses:
                    self.assign_course_combo.addItem(
                        f"{c.course_code} - {c.title}", c.course_id)
                self.assign_session_combo.clear()
                for s in sessions:
                    self.assign_session_combo.addItem(
                        s.name + (" (current)" if s.is_current else ""), s.session_id)
                self.assign_semester_combo.clear()
                for s in semesters:
                    self.assign_semester_combo.addItem(
                        s.name + (" (current)" if s.is_current else ""), s.semester_id)

                lec_map = {l.lecturer_id: l for l in lecturers}
                course_map = {c.course_id: c for c in courses}
                sess_map = {s.session_id: s.name for s in sessions}
                sem_map = {s.semester_id: s.name for s in semesters}

                self.assignment_table.set_data([{
                    "ID": a.assignment_id,
                    "Lecturer": f"{lec_map[a.lecturer_id].first_name} {lec_map[a.lecturer_id].last_name}"
                                if a.lecturer_id in lec_map else "-",
                    "Staff #": lec_map[a.lecturer_id].staff_number if a.lecturer_id in lec_map else "-",
                    "Course": course_map[a.course_id].course_code if a.course_id in course_map else "-",
                    "Title": course_map[a.course_id].title if a.course_id in course_map else "-",
                    "Session": sess_map.get(a.session_id, "-"),
                    "Semester": sem_map.get(a.semester_id, "-"),
                } for a in assignments])
        except Exception as e:
            logger.error(f"Error loading assignments: {e}")

    def assign_course(self):
        """Assign selected course to lecturer."""
        lid = self.assign_lecturer_combo.currentData()
        cid = self.assign_course_combo.currentData()
        sid = self.assign_session_combo.currentData()
        semid = self.assign_semester_combo.currentData()
        if not all([lid, cid, sid, semid]):
            notify_warning(self, "Warning", "Select lecturer, course, session and semester")
            return
        try:
            with get_session() as session:
                admin = session.query(User).filter(User.role == "Administrator").first()
                service = LecturerService(session)
                service.assign_course(lid, cid, sid, semid,
                                      assigned_by=admin.user_id if admin else None)
            notify_info(self, "Success", "Course assigned to lecturer")
            self.load_assignments()
        except Exception as e:
            notify_error(self, "Error", str(e))

    def remove_assignment(self):
        """Remove selected assignment."""
        data = self.assignment_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Select an assignment to remove")
            return
        from PyQt6.QtWidgets import QDialog
        if ConfirmDialog("Confirm", "Remove this course assignment?").exec() != QDialog.DialogCode.Accepted:
            return
        try:
            with get_session() as session:
                service = LecturerService(session)
                service.remove_course_assignment(data["ID"])
            self.load_assignments()
        except Exception as e:
            notify_error(self, "Error", str(e))


# Import QIntValidator
from PyQt6.QtGui import QIntValidator
from ui.shared.components.notifications import notify_info, notify_warning, notify_error
