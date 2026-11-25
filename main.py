"""
Main entry point for Academix application.
"""
import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from ui.shared.main_window import MainWindow
from config.settings import ensure_directories
from utils.logging_config import setup_logging
import logging

# Setup logging
logger = setup_logging()


def _excepthook(exc_type, exc_value, exc_tb):
    """Log unhandled exceptions instead of dying silently."""
    import traceback
    logger.critical("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = _excepthook


def main():
    """
    Main application entry point.
    """
    # Ensure required directories exist
    ensure_directories()

    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("Academix")
    app.setOrganizationName("Academix")

    # Apply theme globally so dialogs, tables, and widgets are styled
    from ui.shared.styles.theme import Theme
    Theme.apply_theme(app)

    # Create main window
    main_window = MainWindow()

    # Connect logout signal
    main_window.logout_requested.connect(lambda: handle_logout(main_window))

    # Show login dialog
    user = main_window.show_login()

    if user:
        # Setup navigation based on user role
        setup_navigation(main_window, user)

        # Show main window
        main_window.show()
        logger.info(f"Application started for user: {user.username} ({user.role})")

        # Run application
        sys.exit(app.exec())
    else:
        logger.info("Application closed without login")
        sys.exit(0)


def _lazy_widget(import_path, class_name, *args):
    """Import and instantiate a widget lazily."""
    import importlib
    module = importlib.import_module(import_path)
    cls = getattr(module, class_name)
    return cls(*args)


def setup_navigation(main_window: MainWindow, user):
    """
    Setup navigation based on user role.
    """
    # Clear existing navigation
    for i in reversed(range(main_window.nav_container.layout().count())):
        widget = main_window.nav_container.layout().itemAt(i).widget()
        if widget:
            widget.deleteLater()

    def show(widget_factory, title):
        def _show():
            main_window.set_content_widget(widget_factory())
        return _show

    # Add role-specific navigation
    if user.role == "Administrator":
        main_window.add_navigation_button("Dashboard", show(lambda: _lazy_widget("ui.admin.dashboard", "AdminDashboardWidget"), "Dashboard"))
        main_window.add_navigation_button("Academic Structure", show(lambda: _lazy_widget("ui.admin.academic_structure", "AcademicStructureWidget"), "Academic Structure"))
        main_window.add_navigation_button("User Management", show(lambda: _lazy_widget("ui.admin.user_management", "UserManagementWidget"), "User Management"))
        main_window.add_navigation_button("Students", show(lambda: _lazy_widget("ui.admin.student_management", "StudentManagementWidget"), "Students"))
        main_window.add_navigation_button("Courses", show(lambda: _lazy_widget("ui.admin.course_management", "CourseManagementWidget"), "Courses"))
        main_window.add_navigation_button("Registration", show(lambda: _lazy_widget("ui.admin.course_registration", "CourseRegistrationWidget"), "Registration"))
        main_window.add_navigation_button("Assessments", show(lambda: _lazy_widget("ui.admin.assessment_management", "AssessmentManagementWidget"), "Assessments"))
        main_window.add_navigation_button("Grading", show(lambda: _lazy_widget("ui.admin.grading_configuration", "GradingConfigurationWidget"), "Grading"))
        main_window.add_navigation_button("Results", show(lambda: _lazy_widget("ui.admin.result_calculation", "ResultCalculationWidget"), "Results"))
        main_window.add_navigation_button("Workflow", show(lambda: _lazy_widget("ui.admin.result_workflow", "ResultWorkflowWidget"), "Workflow"))
        main_window.add_navigation_button("Settings", show(lambda: _lazy_widget("ui.admin.settings", "SettingsWidget"), "Settings"))

    elif user.role == "ExaminationOfficer":
        main_window.add_navigation_button("Dashboard", show(lambda: _lazy_widget("ui.officer.dashboard", "OfficerDashboardWidget"), "Dashboard"))
        main_window.add_navigation_button("Assessments", show(lambda: _lazy_widget("ui.admin.assessment_management", "AssessmentManagementWidget"), "Assessments"))
        main_window.add_navigation_button("Results", show(lambda: _lazy_widget("ui.admin.result_calculation", "ResultCalculationWidget"), "Results"))
        main_window.add_navigation_button("Workflow", show(lambda: _lazy_widget("ui.admin.result_workflow", "ResultWorkflowWidget"), "Workflow"))
        main_window.add_navigation_button("Outstanding Results", show(lambda: _lazy_widget("ui.officer.tools", "OutstandingResultsWidget"), "Outstanding Results"))
        main_window.add_navigation_button("Appeals", show(lambda: _lazy_widget("ui.officer.tools", "AppealsWidget", user.user_id), "Appeals"))
        main_window.add_navigation_button("Transcripts", show(lambda: _lazy_widget("ui.officer.tools", "OfficerTranscriptsWidget", user.user_id), "Transcripts"))

    elif user.role == "Lecturer":
        main_window.add_navigation_button("Dashboard", show(lambda: _lazy_widget("ui.lecturer.dashboard", "LecturerDashboardWidget", user.user_id), "Dashboard"))
        main_window.add_navigation_button("My Courses", show(lambda: _lazy_widget("ui.lecturer.my_courses", "LecturerCoursesWidget", user.user_id), "My Courses"))
        main_window.add_navigation_button("Class List", show(lambda: _lazy_widget("ui.lecturer.class_list", "ClassListWidget", user.user_id), "Class List"))
        main_window.add_navigation_button("Gradebook", show(lambda: _lazy_widget("ui.lecturer.gradebook", "LecturerGradebookWidget", user.user_id), "Gradebook"))
        main_window.add_navigation_button("Submit Results", show(lambda: _lazy_widget("ui.lecturer.submit_results", "LecturerSubmitResultsWidget", user.user_id), "Submit Results"))

    elif user.role == "Student":
        main_window.add_navigation_button("Dashboard", show(lambda: _lazy_widget("ui.student.dashboard", "StudentDashboardWidget", user.user_id), "Dashboard"))
        main_window.add_navigation_button("My Courses", show(lambda: _lazy_widget("ui.student.my_courses", "StudentCoursesWidget", user.user_id), "My Courses"))
        main_window.add_navigation_button("Results", show(lambda: _lazy_widget("ui.student.my_results", "StudentResultsWidget", user.user_id), "My Results"))
        main_window.add_navigation_button("Transcript", show(lambda: _lazy_widget("ui.student.transcript_view", "StudentTranscriptWidget", user.user_id), "Transcript"))
        main_window.add_navigation_button("Academic History", show(lambda: _lazy_widget("ui.student.academic_history", "StudentHistoryWidget", user.user_id), "Academic History"))


def show_placeholder(main_window: MainWindow, title: str):
    """
    Show a placeholder widget for unimplemented screens.
    """
    from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
    from ui.shared.styles.theme import Theme

    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(Theme.SPACING_XL, Theme.SPACING_XL, Theme.SPACING_XL, Theme.SPACING_XL)

    label = QLabel(title)
    label.setProperty("title", True)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(label)

    info = QLabel("This screen is under development.")
    info.setAlignment(Qt.AlignmentFlag.AlignCenter)
    info.setStyleSheet(f"color: {Theme.COLOR_TEXT_LIGHT.name()};")
    layout.addWidget(info)

    layout.addStretch()

    main_window.set_content_widget(widget)


def handle_logout(main_window: MainWindow):
    """
    Handle logout: clear session, return to login screen.
    If login is cancelled, close the application.
    """
    logger.info("User logged out")

    # Clear navigation buttons
    for i in reversed(range(main_window.nav_container.layout().count())):
        widget = main_window.nav_container.layout().itemAt(i).widget()
        if widget:
            widget.deleteLater()

    main_window.set_current_user(None)

    # Show login again
    user = main_window.show_login()
    if user:
        setup_navigation(main_window, user)
        logger.info(f"Application started for user: {user.username} ({user.role})")
    else:
        main_window.close()


if __name__ == "__main__":
    main()
