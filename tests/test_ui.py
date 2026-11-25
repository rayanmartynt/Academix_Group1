"""
UI test script for Academix.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from ui.shared.main_window import MainWindow
from ui.shared.styles.theme import Theme
from config.settings import ensure_directories
from utils.logging_config import setup_logging
import logging

# Setup logging
logger = setup_logging()


def test_ui():
    """
    Test UI display and navigation.
    """
    print("=" * 60)
    print("Academix UI Test")
    print("=" * 60)

    # Ensure directories exist
    ensure_directories()
    print("✓ Directories ensured")

    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("Academix")
    app.setOrganizationName("Academix")

    print("\nCreating main window...")
    try:
        main_window = MainWindow()
        print("✓ Main window created")
    except Exception as e:
        print(f"✗ Failed to create main window: {e}")
        logger.error(f"Main window creation failed: {e}")
        return

    print("\nTesting theme application...")
    try:
        Theme.apply_theme(app)
        print("✓ Theme applied successfully")
    except Exception as e:
        print(f"✗ Theme application failed: {e}")
        logger.error(f"Theme application failed: {e}")
        return

    print("\nTesting sidebar creation...")
    try:
        sidebar = main_window.sidebar
        if sidebar:
            print("✓ Sidebar created")
        else:
            print("✗ Sidebar not created")
            return
    except Exception as e:
        print(f"✗ Sidebar test failed: {e}")
        return

    print("\nTesting navigation buttons...")
    try:
        # Test adding navigation buttons
        btn1 = main_window.add_navigation_button("Test Button 1", lambda: None)
        btn2 = main_window.add_navigation_button("Test Button 2", lambda: None)
        print("✓ Navigation buttons added")
    except Exception as e:
        print(f"✗ Navigation button test failed: {e}")
        return

    print("\nTesting content area...")
    try:
        # Test setting content widget
        from PyQt6.QtWidgets import QLabel
        test_widget = QLabel("Test Content")
        main_window.set_content_widget(test_widget)
        print("✓ Content widget set")
    except Exception as e:
        print(f"✗ Content widget test failed: {e}")
        return

    print("\nTesting user info display...")
    try:
        # Mock user object
        class MockUser:
            def __init__(self):
                self.username = "testuser"
                self.role = "Student"
        
        mock_user = MockUser()
        main_window.set_current_user(mock_user)
        print("✓ User info display set")
    except Exception as e:
        print(f"✗ User info display test failed: {e}")
        return

    print("\n" + "=" * 60)
    print("UI test PASSED!")
    print("=" * 60)
    print("\nNote: UI tests are limited in headless environment.")
    print("For full UI testing, run the application with a display.")


def main():
    """
    Main test function.
    """
    test_ui()


if __name__ == "__main__":
    main()
