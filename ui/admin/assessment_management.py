"""
Assessment management UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QDoubleSpinBox,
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
from services.assessments.assessment_service import AssessmentService
from services.assessments.score_service import AssessmentScoreService
from services.courses.course_service import CourseService
from services.academic_structure.structure_service import AcademicStructureService
from database.models.assessment import Assessment
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
import logging

logger = logging.getLogger(__name__)


class AssessmentManagementWidget(QWidget):
    """Assessment management widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.assessments = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG, Theme.SPACING_LG)
        
        # Title
        title = QLabel("Assessment Management")
        title.setProperty("title", True)
        layout.addWidget(title)
        
        # Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Create tabs
        self.create_assessment_tab()
        self.create_score_entry_tab()
        self.create_score_view_tab()
        self.load_filters()
        self.load_assessments()
    
    def create_assessment_tab(self):
        """Create assessment management tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Assessment Configuration")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Filter bar
        filter_layout = QHBoxLayout()
        
        # Course filter
        self.course_filter = QComboBox()
        self.course_filter.setEditable(True)
        self.course_filter.setPlaceholderText("Select course...")
        self.course_filter.currentTextChanged.connect(self.load_assessments)
        filter_layout.addWidget(self.course_filter)
        
        # Session filter
        self.session_filter = QComboBox()
        self.session_filter.setEditable(False)
        self.session_filter.currentTextChanged.connect(self.load_assessments)
        filter_layout.addWidget(self.session_filter)
        
        # Semester filter
        self.semester_filter = QComboBox()
        self.semester_filter.setEditable(False)
        self.semester_filter.currentTextChanged.connect(self.load_assessments)
        filter_layout.addWidget(self.semester_filter)
        
        layout.addLayout(filter_layout)
        
        # Weight summary
        self.weight_summary = QLabel("")
        self.weight_summary.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
        layout.addWidget(self.weight_summary)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        add_btn = PrimaryButton("Add Assessment")
        add_btn.clicked.connect(self.add_assessment)
        toolbar.addWidget(add_btn)
        
        edit_btn = SecondaryButton("Edit")
        edit_btn.clicked.connect(self.edit_assessment)
        toolbar.addWidget(edit_btn)
        
        delete_btn = DangerButton("Delete")
        delete_btn.clicked.connect(self.delete_assessment)
        toolbar.addWidget(delete_btn)
        
        refresh_btn = SecondaryButton("Refresh")
        refresh_btn.clicked.connect(self.load_assessments)
        toolbar.addWidget(refresh_btn)
        
        toolbar.addStretch()
        
        # Assessment count
        self.count_label = QLabel("0 assessments")
        toolbar.addWidget(self.count_label)
        
        layout.addLayout(toolbar)
        
        # Table
        self.assessment_table = DataTable()
        self.assessment_table.set_columns([
            "ID", "Name", "Type", "Max Score", "Weight %", "Status", "Actions"
        ])
        self.assessment_table.row_double_clicked.connect(self.edit_assessment)
        layout.addWidget(self.assessment_table)
        
        self.tabs.addTab(tab, "Assessments")
    
    def create_score_entry_tab(self):
        """Create score entry tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Score Entry")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Assessment selection
        assessment_layout = QHBoxLayout()
        assessment_label = QLabel("Select Assessment:")
        assessment_layout.addWidget(assessment_label)
        
        self.score_assessment_combo = QComboBox()
        self.score_assessment_combo.setEditable(True)
        self.score_assessment_combo.setPlaceholderText("Select assessment...")
        self.score_assessment_combo.currentTextChanged.connect(self.load_score_roster)
        assessment_layout.addWidget(self.score_assessment_combo)
        
        layout.addLayout(assessment_layout)
        
        # Roster table
        self.score_table = DataTable()
        self.score_table.set_columns([
            "Student Number", "Student Name", "Max Score", "Score", "Percentage", "Status"
        ])
        layout.addWidget(self.score_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        save_btn = PrimaryButton("Save Scores")
        save_btn.clicked.connect(self.save_scores)
        button_layout.addWidget(save_btn)
        
        import_btn = SecondaryButton("Import CSV")
        import_btn.clicked.connect(self.import_scores)
        button_layout.addWidget(import_btn)
        
        export_btn = SecondaryButton("Export CSV")
        export_btn.clicked.connect(self.export_scores)
        button_layout.addWidget(export_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        self.tabs.addTab(tab, "Score Entry")
    
    def create_score_view_tab(self):
        """Create score view tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("Score Summary")
        title.setProperty("heading", True)
        layout.addWidget(title)
        
        # Assessment selection
        view_assessment_layout = QHBoxLayout()
        view_assessment_label = QLabel("Select Assessment:")
        view_assessment_layout.addWidget(view_assessment_label)
        
        self.view_assessment_combo = QComboBox()
        self.view_assessment_combo.setEditable(True)
        self.view_assessment_combo.setPlaceholderText("Select assessment...")
        self.view_assessment_combo.currentTextChanged.connect(self.load_score_summary)
        view_assessment_layout.addWidget(self.view_assessment_combo)
        
        layout.addLayout(view_assessment_layout)
        
        # Summary statistics
        self.summary_stats = QLabel("")
        self.summary_stats.setStyleSheet("font-family: monospace; font-size: 12pt;")
        layout.addWidget(self.summary_stats)
        
        # Score table
        self.summary_table = DataTable()
        self.summary_table.set_columns([
            "Student Number", "Student Name", "Score", "Percentage", "Grade"
        ])
        layout.addWidget(self.summary_table)
        
        self.tabs.addTab(tab, "Score Summary")
    
    def load_filters(self):
        """Load filter dropdowns."""
        try:
            with get_session() as session:
                # Load courses
                courses = session.query(Course).filter(Course.status == "Active").all()
                for course in courses:
                    display_text = f"{course.course_code} - {course.title}"
                    self.course_filter.addItem(display_text, course.course_id)
                    self.score_assessment_combo.addItem(display_text, course.course_id)
                    self.view_assessment_combo.addItem(display_text, course.course_id)
                
                # Load sessions
                sessions = session.query(AcademicSession).all()
                for sess in sessions:
                    self.session_filter.addItem(sess.name, sess.session_id)
                
                # Load semesters
                semesters = session.query(Semester).all()
                for sem in semesters:
                    self.semester_filter.addItem(sem.name, sem.semester_id)
                
                # Set current session/semester if available
                current_session = session.query(AcademicSession).filter(AcademicSession.is_current == True).first()
                if current_session:
                    for i in range(self.session_filter.count()):
                        if self.session_filter.itemData(i) == current_session.session_id:
                            self.session_filter.setCurrentIndex(i)
                            break
                
                current_semester = session.query(Semester).filter(Semester.is_current == True).first()
                if current_semester:
                    for i in range(self.semester_filter.count()):
                        if self.semester_filter.itemData(i) == current_semester.semester_id:
                            self.semester_filter.setCurrentIndex(i)
                            break
        except Exception as e:
            logger.error(f"Error loading filters: {e}")
    
    def load_assessments(self):
        """Load assessments for selected course/session/semester."""
        course_id = self.course_filter.currentData()
        session_id = self.session_filter.currentData()
        semester_id = self.semester_filter.currentData()
        
        if not all([course_id, session_id, semester_id]):
            self.assessment_table.clear()
            self.weight_summary.setText("Please select course, session, and semester")
            return
        
        try:
            with get_session() as session:
                service = AssessmentService(session)
                assessments = service.get_assessments_by_course(course_id, session_id, semester_id)
                self.assessments = assessments
                self.display_assessments(assessments)
                
                # Update weight summary
                summary = service.get_assessment_weight_summary(course_id, session_id, semester_id)
                self.weight_summary.setText(
                    f"Total Weight: {summary['total_weight']}% | "
                    f"Assessments: {summary['assessment_count']} | "
                    f"Remaining: {summary['remaining_weight']}%"
                )
                
                # Update score entry and view combos
                self.update_assessment_combos()
                
        except Exception as e:
            logger.error(f"Error loading assessments: {e}")
            notify_error(self, "Error", f"Failed to load assessments: {e}")
    
    def display_assessments(self, assessments):
        """Display assessments in the table."""
        data = []
        for assessment in assessments:
            data.append({
                "ID": assessment.assessment_id,
                "Name": assessment.name,
                "Type": assessment.type,
                "Max Score": assessment.max_score,
                "Weight %": assessment.weight or 0,
                "Status": assessment.status,
                "Actions": "Edit/Delete"
            })
        
        self.assessment_table.set_data(data)
        self.count_label.setText(f"{len(assessments)} assessments")
    
    def update_assessment_combos(self):
        """Update assessment combos for score entry and view."""
        # Clear combos
        self.score_assessment_combo.clear()
        self.view_assessment_combo.clear()
        
        # Add assessments
        for assessment in self.assessments:
            display_text = f"{assessment.name} ({assessment.type})"
            self.score_assessment_combo.addItem(display_text, assessment.assessment_id)
            self.view_assessment_combo.addItem(display_text, assessment.assessment_id)
    
    def add_assessment(self):
        """Add a new assessment."""
        course_id = self.course_filter.currentData()
        session_id = self.session_filter.currentData()
        semester_id = self.semester_filter.currentData()
        
        if not all([course_id, session_id, semester_id]):
            notify_warning(self, "Warning", "Please select course, session, and semester first")
            return
        
        dialog = FormDialog("Add Assessment", {
            "name": "Assessment Name",
            "type": "Assessment Type",
            "max_score": "Maximum Score",
            "weight": "Weight Percentage",
            "status": "Status"
        }, self)
        
        # Set dropdowns
        dialog.set_combo("type", ["Test", "Assignment", "Project", "Final Examination", "Practical", "Quiz"])
        dialog.set_combo("status", ["Active", "Inactive"], "Active")
        
        # Set numeric validators
        dialog.fields["max_score"].setValidator(QDoubleValidator())
        dialog.fields["weight"].setValidator(QDoubleValidator())
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            try:
                data["course_id"] = course_id
                data["session_id"] = session_id
                data["semester_id"] = semester_id
                data["max_score"] = float(data["max_score"])
                data["weight"] = float(data["weight"])
                
                with get_session() as session:
                    service = AssessmentService(session)
                    service.create_assessment(data)
                    notify_info(self, "Success", "Assessment created successfully")
                    self.load_assessments()
            except Exception as e:
                notify_error(self, "Error", f"Failed to create assessment: {e}")
    
    def edit_assessment(self, row: int = None):
        """Edit an assessment."""
        data = self.assessment_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select an assessment to edit")
            return
        
        assessment_id = data["ID"]
        
        try:
            with get_session() as session:
                assessment = session.query(Assessment).filter(Assessment.assessment_id == assessment_id).first()
                if not assessment:
                    notify_warning(self, "Error", "Assessment not found")
                    return
                
                dialog = FormDialog("Edit Assessment", {
                    "name": "Assessment Name",
                    "type": "Assessment Type",
                    "max_score": "Maximum Score",
                    "weight": "Weight Percentage",
                    "status": "Status"
                }, self)
                
                # Pre-fill form
                dialog.fields["name"].setText(assessment.name)
                dialog.fields["max_score"].setText(str(assessment.max_score))
                dialog.fields["weight"].setText(str(assessment.weight or 0))
                dialog.set_combo("type", ["Test", "Assignment", "Project", "Final Examination", "Practical", "Quiz"], assessment.type)
                dialog.set_combo("status", ["Active", "Inactive"], assessment.status)
                
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    update_data = dialog.result_data
                    update_data["max_score"] = float(update_data["max_score"])
                    update_data["weight"] = float(update_data["weight"])
                    
                    service = AssessmentService(session)
                    service.update_assessment(assessment_id, update_data)
                    notify_info(self, "Success", "Assessment updated successfully")
                    self.load_assessments()
        except Exception as e:
            notify_error(self, "Error", f"Failed to update assessment: {e}")
    
    def delete_assessment(self):
        """Delete an assessment."""
        data = self.assessment_table.get_selected_row_data()
        if not data:
            notify_warning(self, "Warning", "Please select an assessment to delete")
            return
        
        assessment_id = data["ID"]
        assessment_name = data["Name"]
        
        # Confirm deletion
        if not ConfirmDialog("Confirm Delete", f"Are you sure you want to delete assessment '{assessment_name}'?", self).exec() == QDialog.DialogCode.Accepted:
            return
        
        try:
            with get_session() as session:
                service = AssessmentService(session)
                service.delete_assessment(assessment_id)
                notify_info(self, "Success", "Assessment deleted successfully")
                self.load_assessments()
        except Exception as e:
            notify_error(self, "Error", f"Failed to delete assessment: {e}")
    
    def load_score_roster(self):
        """Load score entry roster for selected assessment."""
        assessment_id = self.score_assessment_combo.currentData()
        
        if not assessment_id:
            self.score_table.clear()
            return
        
        try:
            with get_session() as session:
                score_service = AssessmentScoreService(session)
                
                # Get assessment details
                assessment = session.query(Assessment).filter(Assessment.assessment_id == assessment_id).first()
                if not assessment:
                    return
                
                # Get course registrations for this course/session/semester
                from database.models.course_registration import CourseRegistration
                from database.models.student import Student
                
                registrations = session.query(CourseRegistration).join(Student).filter(
                    CourseRegistration.course_id == assessment.course_id,
                    CourseRegistration.session_id == assessment.session_id,
                    CourseRegistration.semester_id == assessment.semester_id,
                    CourseRegistration.status == "Registered"
                ).all()
                
                # Get existing scores
                existing_scores = {}
                for reg in registrations:
                    score = score_service.get_score_by_student_assessment(
                        reg.student_id, assessment_id
                    )
                    if score:
                        existing_scores[reg.student_id] = score
                
                # Display roster
                data = []
                for reg in registrations:
                    student = session.query(Student).filter(Student.student_id == reg.student_id).first()
                    if student:
                        score = existing_scores.get(reg.student_id)
                        score_value = score.score if score else ""
                        percentage = (score.score / assessment.max_score * 100) if score and assessment.max_score > 0 else ""
                        
                        data.append({
                            "Student Number": student.student_number,
                            "Student Name": student.full_name,
                            "Max Score": assessment.max_score,
                            "Score": score_value,
                            "Percentage": f"{percentage:.1f}%" if percentage != "" else "",
                            "Status": "Entered" if score else "Pending",
                            "_registration_id": reg.registration_id,
                            "_student_id": reg.student_id
                        })
                
                self.score_table.set_data(data)
                
        except Exception as e:
            logger.error(f"Error loading score roster: {e}")
            notify_error(self, "Error", f"Failed to load score roster: {e}")
    
    def save_scores(self):
        """Save scores from score entry table."""
        assessment_id = self.score_assessment_combo.currentData()
        
        if not assessment_id:
            notify_warning(self, "Warning", "Please select an assessment")
            return
        
        # Get current user (for entered_by)
        # In a real implementation, this would come from the logged-in user
        entered_by = 1  # Placeholder
        
        try:
            with get_session() as session:
                score_service = AssessmentScoreService(session)
                
                # Get table data
                row_count = self.score_table.rowCount()
                scores_to_save = []
                errors = []
                
                for row in range(row_count):
                    registration_id = self.score_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
                    score_text = self.score_table.item(row, 3).text()  # Score column
                    
                    if score_text and score_text.strip():
                        try:
                            score_value = float(score_text)
                            scores_to_save.append({
                                "assessment_id": assessment_id,
                                "registration_id": registration_id,
                                "score": score_value
                            })
                        except ValueError:
                            errors.append(f"Row {row + 1}: Invalid score value")
                
                if not scores_to_save:
                    notify_warning(self, "Warning", "No scores to save")
                    return
                
                # Save scores
                results = score_service.bulk_enter_scores(scores_to_save, entered_by)
                
                # Show results
                message = f"Score entry completed:\n\n"
                message += f" Successful: {results['success']}\n"
                message += f" Failed: {results['failed']}\n"
                
                if results['errors']:
                    message += f"\nErrors:\n"
                    for error in results['errors'][:5]:
                        message += f"  - {error}\n"
                
                notify_info(self, "Score Entry Results", message)
                self.load_score_roster()  # Refresh
                
        except Exception as e:
            logger.error(f"Error saving scores: {e}")
            notify_error(self, "Error", f"Failed to save scores: {e}")
    
    def import_scores(self):
        """Import scores from CSV."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Scores CSV", "", "CSV Files (*.csv);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            import csv
            csv_data = []
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    csv_data.append(row)
            
            if not csv_data:
                notify_warning(self, "Warning", "CSV file is empty")
                return
            
            entered_by = 1  # Placeholder
            
            with get_session() as session:
                score_service = AssessmentScoreService(session)
                results = score_service.import_scores_from_csv(csv_data, entered_by)
            
            # Show results
            message = f"Import completed:\n\n"
            message += f" Successful: {results['success']}\n"
            message += f" Failed: {results['failed']}\n"
            
            if results['errors']:
                message += f"\nErrors:\n"
                for error in results['errors'][:10]:
                    message += f"  - {error}\n"
            
            notify_info(self, "Import Results", message)
            
        except Exception as e:
            logger.error(f"Error importing scores: {e}")
            notify_error(self, "Error", f"Failed to import scores: {e}")
    
    def export_scores(self):
        """Export scores to CSV."""
        assessment_id = self.score_assessment_combo.currentData()
        
        if not assessment_id:
            notify_warning(self, "Warning", "Please select an assessment")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Scores CSV", "scores.csv", "CSV Files (*.csv);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            with get_session() as session:
                score_service = AssessmentScoreService(session)
                scores = score_service.get_scores_by_assessment(assessment_id)
                csv_data = score_service.export_scores_to_csv(scores)
            
            # Write CSV file
            import csv
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                if csv_data:
                    writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                    writer.writeheader()
                    writer.writerows(csv_data)
            
            notify_info(self, "Success", f"Scores exported to {file_path}")
            
        except Exception as e:
            logger.error(f"Error exporting scores: {e}")
            notify_error(self, "Error", f"Failed to export scores: {e}")
    
    def load_score_summary(self):
        """Load score summary for selected assessment."""
        assessment_id = self.view_assessment_combo.currentData()
        
        if not assessment_id:
            self.summary_table.clear()
            self.summary_stats.setText("")
            return
        
        try:
            with get_session() as session:
                score_service = AssessmentScoreService(session)
                
                # Get summary statistics
                summary = score_service.get_assessment_score_summary(assessment_id)
                
                stats_text = f"""
Total Students: {summary['total_students']}
Scores Entered: {summary['scores_entered']}
Average Score: {summary['average_score']:.2f}
Highest Score: {summary['highest_score']:.2f}
Lowest Score: {summary['lowest_score']:.2f}
Pass Rate: {summary['pass_rate']:.1f}%
                """
                self.summary_stats.setText(stats_text)
                
                # Get detailed scores
                scores = score_service.get_scores_by_assessment(assessment_id)
                
                data = []
                for score in scores:
                    registration = session.query(CourseRegistration).filter(
                        CourseRegistration.registration_id == score.registration_id
                    ).first()
                    student = session.query(Student).filter(
                        Student.student_id == registration.student_id
                    ).first() if registration else None
                    
                    assessment = session.query(Assessment).filter(
                        Assessment.assessment_id == assessment_id
                    ).first()
                    
                    percentage = (score.score / assessment.max_score * 100) if assessment and assessment.max_score > 0 else 0
                    
                    data.append({
                        "Student Number": student.student_number if student else "N/A",
                        "Student Name": student.full_name if student else "N/A",
                        "Score": score.score,
                        "Percentage": f"{percentage:.1f}%",
                        "Grade": "N/A"  # Would be calculated from grading service
                    })
                
                self.summary_table.set_data(data)
                
        except Exception as e:
            logger.error(f"Error loading score summary: {e}")
            notify_error(self, "Error", f"Failed to load score summary: {e}")


# Import validators
from PyQt6.QtGui import QDoubleValidator
from ui.shared.components.notifications import notify_info, notify_warning, notify_error
