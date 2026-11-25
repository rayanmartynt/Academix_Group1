"""
Application settings configuration.
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Application settings
APP_NAME = "Academix"
APP_VERSION = "1.0.0"
APP_TITLE = "Digital Exam & Results Management System"

# Debug mode (set via environment variable)
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# Database settings
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "academix")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "10"))
DB_MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "20"))
DB_POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "30"))
DB_POOL_RECYCLE = int(os.getenv("DB_POOL_RECYCLE", "3600"))

# Database URL for SQLAlchemy
DATABASE_URL = f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Security settings
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
SESSION_TIMEOUT_MINUTES = int(os.getenv("SESSION_TIMEOUT_MINUTES", "30"))
MAX_LOGIN_ATTEMPTS = int(os.getenv("MAX_LOGIN_ATTEMPTS", "5"))
LOGIN_LOCKOUT_MINUTES = int(os.getenv("LOGIN_LOCKOUT_MINUTES", "10"))

# Password hashing settings
PASSWORD_HASH_ALGORITHM = os.getenv("PASSWORD_HASH_ALGORITHM", "argon2")
# Argon2 settings
ARGON2_TIME_COST = int(os.getenv("ARGON2_TIME_COST", "3"))
ARGON2_MEMORY_COST = int(os.getenv("ARGON2_MEMORY_COST", "65536"))
ARGON2_PARALLELISM = int(os.getenv("ARGON2_PARALLELISM", "4"))
# Bcrypt settings (fallback)
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))

# UI settings
WINDOW_WIDTH = int(os.getenv("WINDOW_WIDTH", "1280"))
WINDOW_HEIGHT = int(os.getenv("WINDOW_HEIGHT", "720"))
MIN_WINDOW_WIDTH = int(os.getenv("MIN_WINDOW_WIDTH", "1024"))
MIN_WINDOW_HEIGHT = int(os.getenv("MIN_WINDOW_HEIGHT", "600"))

# File paths
RESOURCES_DIR = BASE_DIR / "resources"
ICONS_DIR = RESOURCES_DIR / "icons"
IMAGES_DIR = RESOURCES_DIR / "images"
FONTS_DIR = RESOURCES_DIR / "fonts"
STYLES_DIR = RESOURCES_DIR / "styles"

# Logging settings
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "academix.log"

# Backup settings
BACKUP_DIR = BASE_DIR / "backups"
MAX_BACKUPS = int(os.getenv("MAX_BACKUPS", "10"))

# Grading settings (defaults - can be overridden in database)
DEFAULT_GRADE_SCALE = {
    "A+": {"min": 90, "max": 100, "points": 5.0},
    "A": {"min": 85, "max": 89, "points": 4.5},
    "A-": {"min": 80, "max": 84, "points": 4.0},
    "B+": {"min": 75, "max": 79, "points": 3.5},
    "B": {"min": 70, "max": 74, "points": 3.0},
    "B-": {"min": 65, "max": 69, "points": 2.5},
    "C+": {"min": 60, "max": 64, "points": 2.0},
    "C": {"min": 55, "max": 59, "points": 1.5},
    "C-": {"min": 50, "max": 54, "points": 1.0},
    "F": {"min": 0, "max": 49, "points": 0.0},
}

# Assessment types (NO Midterm)
DEFAULT_ASSESSMENT_TYPES = [
    "Test",
    "Assignment",
    "Project",
    "Final Examination",
    "Practical",
    "Quiz",
]

# Special statuses
SPECIAL_STATUSES = ["GNS", "DNA", "DNS"]

# Result statuses
RESULT_STATUSES = [
    "Draft",
    "Submitted",
    "Under Review",
    "Rejected",
    "Approved",
    "Published",
    "Archived",
]

# User roles
USER_ROLES = ["Administrator", "ExaminationOfficer", "Lecturer", "Student"]

# Student statuses
STUDENT_STATUSES = ["Active", "Suspended", "Graduated", "Withdrawn", "Deferred"]

# Course statuses
COURSE_STATUSES = ["Active", "Inactive"]

# Registration statuses
REGISTRATION_STATUSES = ["Registered", "Dropped", "Completed"]

# Appeal statuses
APPEAL_STATUSES = ["Submitted", "Under Review", "Awaiting Lecturer", "Resolved", "Rejected"]

# Academic standing
ACADEMIC_STANDINGS = ["Good Standing", "Probation", "Suspension", "Warning"]


def get_database_url() -> str:
    """Get the database connection URL."""
    return DATABASE_URL


def is_debug() -> bool:
    """Check if debug mode is enabled."""
    return DEBUG


def ensure_directories() -> None:
    """Ensure required directories exist."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    RESOURCES_DIR.mkdir(parents=True, exist_ok=True)
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    STYLES_DIR.mkdir(parents=True, exist_ok=True)
