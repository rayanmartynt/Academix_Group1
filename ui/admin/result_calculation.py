"""
Result calculation UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QDoubleSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout, QTabWidget,
    QProgressBar
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from ui.shared.styles.theme import Theme
from ui.shared.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from ui.shared.components.dialogs import FormDialog, ConfirmDialog
from ui.shared.components.tables import DataTable
from config.database import get_session
from services.results.calculation_engine import ResultCalculationEngine
from services.courses.course_service import CourseService
from services.academic_structure.structure_service import AcademicStructureService
from database.models.course_result import CourseResult
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.student import Student
import logging
from ui.shared.components.notifications import notify_info, notify_warning, notify_error

logger = logging.getLogger(__name__)


class ResultCalculationWidget(QWidget):
    """Result calculation widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.results = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)
        
        # Title
        title = QLabel("Result Calculation & Management")
        title.setProperty("title", True)
        layout.addWidget(title)
        
        # Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Create tabs
        self.create_calculation_tab()
        self.create_results_tab()
        self.create_statistics_tab()
        self.load_filters()
    
    def create_calculation_tab(self):
        """Create result calculation tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Calculate Results")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Course selection
        course_layout = QHBoxLayout()
        course_label = QLabel("Select Course:")
        course_layout.addWidget(course_label)
        
        self.course_combo = QComboBox()
        self.course_combo.setEditable(True)
        self.course_combo.setPlaceholderText("Select course...")
        course_layout.addWidget(self.course_combo)
        
        layout.addLayout(course_layout)
        
        # Session and semester selection
        session_layout = QHBoxLayout()
        
        session_label = QLabel("Academic Session:")
        session_layout.addWidget(session_label)
        
        self.session_combo = QComboBox()
        self.session_combo.setEditable(False)
        session_layout.addWidget(self.session_combo)
        
        semester_label = QLabel("Semester:")
        session_layout.addWidget(semester_label)
        
        self.semester_combo = QComboBox()
        self.semester_combo.setEditable(False)
        session_layout.addWidget(self.semester_combo)
        
        layout.addLayout(session_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        calculate_btn = PrimaryButton("Calculate Results")
        calculate_btn.clicked.connect(self.calculate_results)
        button_layout.addWidget(calculate_btn)
        
        save_btn = SecondaryButton("Save Results")
        save_btn.clicked.connect(self.save_results)
        button_layout.addWidget(save_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Results preview table
        preview_label = QLabel("Results Preview:")
        layout.addWidget(preview_label)
        
        self.preview_table = DataTable()
        self.preview_table.set_columns([
            "Student Number", "Student Name", "Total Score", "Percentage", 
            "Grade", "Grade Points", "Status"
        ])
        layout.addWidget(self.preview_table)
        
        self.tabs.addTab(tab, "Calculate Results")
    
    def create_results_tab(self):
        """Create results management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Course Results")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Filters
        filter_layout = QHBoxLayout()
        
        # Course filter
        self.results_course_combo = QComboBox()
        self.results_course_combo.setEditable(True)
        self.results_course_combo.setPlaceholderText("Select course...")
        self.results_course_combo.currentTextChanged.connect(self.load_results)
        filter_layout.addWidget(self.results_course_combo)
        
        # Session filter
        self.results_session_combo = QComboBox()
        self.results_session_combo.setEditable(False)
        self.results_session_combo.currentTextChanged.connect(self.load_results)
        filter_layout.addWidget(self.results_session_combo)
        
        # Semester filter
        self.results_semester_combo = QComboBox()
        self.results_semester_combo.setEditable(False)
        self.results_semester_combo.currentTextChanged.connect(self.load_results)
        filter_layout.addWidget(self.results_semester_combo)
        
        # Status filter
        self.results_status_combo = QComboBox()
        self.results_status_combo.addItems(["All", "Draft", "Submitted", "Under Review", "Approved", "Published", "Rejected"])
        self.results_status_combo.currentTextChanged.connect(self.load_results)
        filter_layout.addWidget(self.results_status_combo)
        
        layout.addLayout(filter_layout)
        
        # Table
        self.results_table = DataTable()
        self.results_table.set_columns([
            "ID", "Student Number", "Student Name", "Course", "Percentage", 
            "Grade", "Grade Points", "Status", "Actions"
        ])
        self.results_table.row_double_clicked.connect(self.view_result_details)
        layout.addWidget(self.results_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        submit_btn = PrimaryButton("Submit for Review")
        submit_btn.clicked.connect(self.submit_results)
        button_layout.addWidget(submit_btn)
        
        publish_btn = PrimaryButton("Publish Results")
        publish_btn.clicked.connect(self.publish_results)
        button_layout.addWidget(publish_btn)
        
        export_btn = SecondaryButton("Export CSV")
        export_btn.clicked.connect(self.export_results)
        button_layout.addWidget(export_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_results)
        button_layout.addWidget(refresh_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        self.tabs.addTab(tab, "Course Results")
        
        # Load results
        self.load_results()
    
    def create_statistics_tab(self):
        """Create statistics tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Result Statistics")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Course selection
        stats_course_layout = QHBoxLayout()
        stats_course_label = QLabel("Select Course:")
        stats_course_layout.addWidget(stats_course_label)
        
        self.stats_course_combo = QComboBox()
        self.stats_course_combo.setEditable(True)
        self.stats_course_combo.setPlaceholderText("Select course...")
        self.stats_course_combo.currentTextChanged.connect(self.load_statistics)
        stats_course_layout.addWidget(self.stats_course_combo)
        
        layout.addLayout(stats_course_layout)
        
        # Session and semester selection
        stats_session_layout = QHBoxLayout()
        
        stats_session_label = QLabel("Academic Session:")
        stats_session_layout.addWidget(stats_session_label)
        
        self.stats_session_combo = QComboBox()
        self.stats_session_combo.setEditable(False)
        self.stats_session_combo.currentTextChanged.connect(self.load_statistics)
        stats_session_layout.addWidget(self.stats_session_combo)
        
        stats_semester_label = QLabel("Semester:")
        stats_session_layout.addWidget(stats_semester_label)
        
        self.stats_semester_combo = QComboBox()
        self.stats_semester_combo.setEditable(False)
        self.stats_semester_combo.currentTextChanged.connect(self.load_statistics)
        stats_session_layout.addWidget(self.stats_semester_combo)
        
        layout.addLayout(stats_session_layout)
        
        # Statistics display
        self.stats_label = QLabel("")
        self.stats_label.setStyleSheet("font-family: monospace; font-size: 12pt;")
        layout.addWidget(self.stats_label)
        
        # Grade distribution table
        grade_label = QLabel("Grade Distribution:")
        layout.addWidget(grade_label)
        
        self.grade_distribution_table = DataTable()
        self.grade_distribution_table.set_columns(["Grade", "Count", "Percentage"])
        layout.addWidget(self.grade_distribution_table)
        
        self.tabs.addTab(tab, "Statistics")
        
        # Load statistics
        self.load_statistics()
    
    def load_filters(self):
        """Load filter dropdowns."""
        try:
            with get_session() as session:
                # Load courses
                courses = session.query(Course).filter(Course.status == "Active").all()
                for course in courses:
                    display_text = f"{course.course_code} - {course.title}"
                    self.course_combo.addItem(display_text, course.course_id)
                    self.results_course_combo.addItem(display_text, course.course_id)
                    self.stats_course_combo.addItem(display_text, course.course_id)
                
                # Load sessions
                sessions = session.query(AcademicSession).all()
                for sess in sessions:
                    self.session_combo.addItem(sess.name, sess.session_id)
                    self.results_session_combo.addItem(sess.name, sess.session_id)
                    self.stats_session_combo.addItem(sess.name, sess.session_id)
                
                # Load semesters
                semesters = session.query(Semester).all()
                for sem in semesters:
                    self.semester_combo.addItem(sem.name, sem.semester_id)
                    self.results_semester_combo.addItem(sem.name, sem.semester_id)
                    self.stats_semester_combo.addItem(sem.name, sem.semester_id)
                
                # Set current session/semester if available
                current_session = session.query(AcademicSession).filter(AcademicSession.is_current == True).first()
                if current_session:
                    for i in range(self.session_combo.count()):
                        if self.session_combo.itemData(i) == current_session.session_id:
                            self.session_combo.setCurrentIndex(i)
                            break
                    for i in range(self.results_session_combo.count()):
                        if self.results_session_combo.itemData(i) == current_session.session_id:
                            self.results_session_combo.setCurrentIndex(i)
                            break
                    for i in range(self.stats_session_combo.count()):
                        if self.stats_session_combo.itemData(i) == current_session.session_id:
                            self.stats_session_combo.setCurrentIndex(i)
                            break
                
                current_semester = session.query(Semester).filter(Semester.is_current == True).first()
                if current_semester:
                    for i in range(self.semester_combo.count()):
                        if self.semester_combo.itemData(i) == current_semester.semester_id:
                            self.semester_combo.setCurrentIndex(i)
                            break
                    for i in range(self.results_semester_combo.count()):
                        if self.results_semester_combo.itemData(i) == current_semester.semester_id:
                            self.results_semester_combo.setCurrentIndex(i)
                            break
                    for i in range(self.stats_semester_combo.count()):
                        if self.stats_semester_combo.itemData(i) == current_semester.semester_id:
                            self.stats_semester_combo.setCurrentIndex(i)
                            break
        except Exception as e:
            logger.error(f"Error loading filters: {e}")
    
    def calculate_results(self):
        """Calculate results for selected course/session/semester."""
        course_id = self.course_combo.currentData()
        session_id = self.session_combo.currentData()
        semester_id = self.semester_combo.currentData()
        
        if not all([course_id, session_id, semester_id]):
            notify_warning(self, "Warning", "Please select course, session, and semester")
            return
        
        # Confirm calculation
        if not ConfirmDialog(
            "Confirm Calculation",
            "This will calculate results for all registered students. Continue?",
            self
        ).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            
            with get_session() as session:
                engine = ResultCalculationEngine(session)
                
                # Calculate and save results
                result = engine.calculate_and_save_results(course_id, session_id, semester_id)
                
                self.progress_bar.setValue(100)
                
                # Show results
                message = f"Result calculation completed:\n\n"
                message += f"Total registrations: {result['total']}\n"
                message += f"Calculated: {result['calculated']}\n"
                message += f"Saved: {result['saved']}\n"
                message += f"Errors: {len(result['errors'])}\n"
                
                if result['errors']:
                    message += f"\nErrors:\n"
                    for error in result['errors'][:5]:
                        message += f"  - Registration {error['registration_id']}: {error['error']}\n"
                
                notify_info(self, "Calculation Results", message)
                
                # Refresh results tab
                self.load_results()
                
        except Exception as e:
            logger.error(f"Error calculating results: {e}")
            notify_error(self, "Error", f"Failed to calculate results: {e}")
        finally:
            self.progress_bar.setVisible(False)
    
    def save_results(self):
        """Save calculated results."""
        # This is handled automatically in calculate_results
        notify_info(self, "Info", "Results are saved automatically during calculation")
    
    def load_results(self):
        """Load course results."""
        course_id = self.results_course_combo.currentData()
        session_id = self.results_session_combo.currentData()
        semester_id = self.results_semester_combo.currentData()
        status = self.results_status_combo.currentText()
        
        if not all([course_id, session_id, semester_id]):
            self.results_table.clear()
            return
        
        try:
            with get_session() as session:
                engine = ResultCalculationEngine(session)
                results = engine.get_course_results(course_id, session_id, semester_id)
                
                # Filter by status
                if status != "All":
                    results = [r for r in results if r.status == status]
                
                self.results = results
                self.display_results(results)
                
        except Exception as e:
            logger.error(f"Error loading results: {e}")
            notify_error(self, "Error", f"Failed to load results: {e}")
    
    def display_results(self, results):
        """Display results in the table."""
        data = []
        for result in results:
            # Get student info
            student = None
            course = None
            
            with get_session() as session:
                reg = session.query(CourseRegistration).filter(
                    CourseRegistration.registration_id == result.registration_id).first()
                student = session.query(Student).filter(
                    Student.student_id == reg.student_id).first() if reg else None
                course = session.query(Course).filter(
                    Course.course_id == reg.course_id).first() if reg else None
            
            data.append({
                "ID": result.result_id,
                "Student Number": student.student_number if student else "N/A",
                "Student Name": student.full_name if student else "N/A",
                "Course": course.course_code if course else "N/A",
                "Percentage": f"{result.total_score:.1f}" if result.total_score is not None else "N/A",
                "Grade": result.grade_symbol or "N/A",
                "Grade Points": result.grade_points or "N/A",
                "Status": result.status,
                "Actions": "View/Submit/Publish"
            })
        
        self.results_table.set_data(data)
    
    def view_result_details(self, row: int):
        """View result details."""
        data = self.results_table.get_selected_row_data()
        if not data:
            return
        
        result_id = data["ID"]
        
        try:
            with get_session() as session:
                result = session.query(CourseResult).filter(CourseResult.result_id == result_id).first()
                if not result:
                    notify_warning(self, "Error", "Result not found")
                    return
                
                # Get related data via registration
                reg = session.query(CourseRegistration).filter(
                    CourseRegistration.registration_id == result.registration_id).first()
                student = session.query(Student).filter(
                    Student.student_id == reg.student_id).first() if reg else None
                course = session.query(Course).filter(
                    Course.course_id == reg.course_id).first() if reg else None
                
                # Create details dialog
                dialog = QDialog(self)
                dialog.setWindowTitle("Result Details")
                dialog.setModal(True)
                dialog.resize(600, 500)
                
                layout = QVBoxLayout(dialog)
                
                # Title
                title = QLabel("Result Details")
                title.setProperty("heading", True)
                layout.addWidget(title)
                
                # Details
                details_text = f"""
Student: {student.full_name if student else 'N/A'} ({student.student_number if student else 'N/A'})
Course: {course.course_code if course else 'N/A'} - {course.title if course else 'N/A'}
Total Score: {result.total_score:.2f}
Grade: {result.grade_symbol or 'N/A'}
Grade Points: {result.grade_points or 'N/A'}
Status: {result.status}
Credit Units: {result.credit_units or 'N/A'}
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
            notify_error(self, "Error", f"Failed to load result details: {e}")
    
    def submit_results(self):
        """Submit results for review."""
        data = self.results_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select results to submit")
            return
        
        # In a real implementation, this would update status to Submitted
        # For now, just show a message
        notify_info(self, "Info", "Result submission workflow will be implemented in Phase 5")
    
    def publish_results(self):
        """Publish results."""
        data = self.results_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select results to publish")
            return
        
        # In a real implementation, this would update status to Published
        # For now, just show a message
        notify_info(self, "Info", "Result publication workflow will be implemented in Phase 5")
    
    def export_results(self):
        """Export results to CSV."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Results CSV", "results.csv", "CSV Files (*.csv);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            import csv
            csv_data = []
            for result in self.results:
                student = None
                course = None
                
                with get_session() as session:
                    reg = session.query(CourseRegistration).filter(
                        CourseRegistration.registration_id == result.registration_id).first()
                    student = session.query(Student).filter(
                        Student.student_id == reg.student_id).first() if reg else None
                    course = session.query(Course).filter(
                        Course.course_id == reg.course_id).first() if reg else None
                
                csv_data.append({
                    "result_id": result.result_id,
                    "student_number": student.student_number if student else "",
                    "student_name": student.full_name if student else "",
                    "course_code": course.course_code if course else "",
                    "course_title": course.title if course else "",
                    "total_score": result.total_score,
                    "grade": result.grade_symbol or "",
                    "grade_points": result.grade_points or "",
                    "status": result.status,
                    "credit_units": result.credit_units or ""
                })
            
            # Write CSV file
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                if csv_data:
                    writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                    writer.writeheader()
                    writer.writerows(csv_data)
            
            notify_info(self, "Success", f"Results exported to {file_path}")
            
        except Exception as e:
            logger.error(f"Error exporting results: {e}")
            notify_error(self, "Error", f"Failed to export results: {e}")
    
    def load_statistics(self):
        """Load result statistics."""
        course_id = self.stats_course_combo.currentData()
        session_id = self.stats_session_combo.currentData()
        semester_id = self.stats_semester_combo.currentData()
        
        if not all([course_id, session_id, semester_id]):
            self.stats_label.setText("Please select course, session, and semester")
            self.grade_distribution_table.clear()
            return
        
        try:
            with get_session() as session:
                engine = ResultCalculationEngine(session)
                stats = engine.get_result_statistics(course_id, session_id, semester_id)
                
                # Display statistics
                stats_text = f"""
Total Results: {stats['total_results']}
Published: {stats['published']}
Draft: {stats['draft']}
Average Percentage: {stats['average_percentage']:.2f}%
Average GPA: {stats['average_gpa']:.2f}
Pass Rate: {stats['pass_rate']:.1f}%
Fail Rate: {stats['fail_rate']:.1f}%
                """
                self.stats_label.setText(stats_text)
                
                # Display grade distribution
                grade_data = []
                total = stats['total_results']
                for grade, count in sorted(stats['grade_distribution'].items()):
                    percentage = (count / total * 100) if total > 0 else 0
                    grade_data.append({
                        "Grade": grade,
                        "Count": count,
                        "Percentage": f"{percentage:.1f}%"
                    })
                
                self.grade_distribution_table.set_data(grade_data)
                
        except Exception as e:
            logger.error(f"Error loading statistics: {e}")
            notify_error(self, "Error", f"Failed to load statistics: {e}")
