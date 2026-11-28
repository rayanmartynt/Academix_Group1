# Academix - Digital Exam & Results Management System

A professional, database-driven desktop application for managing academic examination and results in educational institutions.

## Overview

Academix is a comprehensive Digital Exam & Results Management System designed to replace manual, spreadsheet-based, and fragmented examination score management processes. The system provides a centralized, secure, and auditable infrastructure for managing the complete academic examination and results lifecycle.

## Features

- **Secure Authentication** - Role-based access control with password hashing
- **User Management** - Administrator, Examination Officer, Lecturer, Student roles
- **Academic Structure** - Faculties, departments, programmes, courses
- **Course Registration** - Student enrollment management
- **Assessment Management** - Configurable assessment components (NO Midterm)
- **Digital Gradebook** - Efficient score entry and management
- **Grading System** - Official grades: A+, A, A-, B+, B, B-, C+, C, C-, F (NO D)
- **Special Statuses** - GNS, DNA, DNS handling
- **Result Workflow** - Draft → Submitted → Reviewed → Approved → Published
- **GPA/CGPA Calculation** - Credit-weighted calculations
- **Student Portal** - View results, academic history, transcripts
- **Result Appeals** - Formal appeal system
- **Audit Trail** - Complete audit logging
- **Reporting** - Various academic reports

## Technology Stack

- **Frontend**: Python 3, PyQt6
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **Migrations**: Alembic
- **Password Hashing**: Argon2/Bcrypt
- **Testing**: Pytest

## Installation

### Prerequisites

- Python 3.8 or higher
- PostgreSQL 12 or higher
- pip (Python package manager)

### Step 1: Clone the Repository

```bash
git clone https://github.com/rayanmartynt/Academix_Group1.git
cd Academix
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and configure your settings:

```env
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=academix
DB_USER=postgres
DB_PASSWORD=your_password

# Application
SECRET_KEY=your-secret-key
DEBUG=False
```

### Step 5: Create Database

Create a PostgreSQL database named `academix`:

```sql
CREATE DATABASE academix;
```

### Step 6: Run Database Migrations

```bash
alembic upgrade head
```

### Step 7: Seed Development Data (Optional)

For development, you can seed the database with sample data:

```bash
python -m database.seed
```

## Usage

### Running the Application

```bash
python main.py
```

The application will:
1. Show a login dialog
2. Authenticate the user
3. Display role-specific navigation
4. Provide access to role-specific features

### Default Credentials (Development)

If you seeded the database, you can use:

- **Administrator**: admin@academix.com / Admin123!
- **Examination Officer**: officer@academix.com / Officer123!
- **Lecturer**: lecturer@academix.com / Lecturer123!
- **Student**: student@academix.com / Student123!

**WARNING**: These are for development only. Change in production!

## Project Structure

```
Academix/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .gitignore             # Git ignore rules
├── alembic.ini            # Database migration config
│
├── config/
│   ├── settings.py        # Application settings
│   └── database.py        # Database configuration
│
├── database/
│   ├── models/            # SQLAlchemy models
│   ├── migrations/        # Alembic migrations
│   ├── seed/              # Development seed data
│   └── sql/               # Raw SQL scripts
│
├── domain/                # Business domain models
│   ├── users/
│   ├── academic/
│   ├── courses/
│   ├── assessments/
│   ├── grading/
│   ├── results/
│   └── appeals/
│
├── repositories/          # Data access layer
│
├── services/              # Business logic layer
│   ├── authentication/
│   ├── students/
│   ├── lecturers/
│   ├── courses/
│   ├── registration/
│   ├── assessments/
│   ├── gradebook/
│   ├── grading/
│   ├── results/
│   ├── transcripts/
│   ├── appeals/
│   ├── reporting/
│   ├── notifications/
│   └── auditing/
│
├── ui/                    # User interface
│   ├── shared/            # Shared components
│   ├── authentication/    # Login, password
│   ├── admin/             # Admin screens
│   ├── lecturer/          # Lecturer screens
│   ├── examination/       # Examination officer screens
│   └── student/           # Student screens
│
├── resources/             # Static resources
│   ├── icons/
│   ├── images/
│   ├── fonts/
│   └── styles/
│
├── utils/                 # Utility functions
│
├── tests/                 # Test suite
│   ├── unit/
│   ├── integration/
│   ├── database/
│   └── ui/
│
└── docs/                  # Documentation
    ├── architecture/
    ├── database/
    ├── workflows/
    └── user_guides/
```

## Development

### Running Tests

```bash
pytest
```

### Code Coverage

```bash
pytest --cov=. --cov-report=html
```

### Database Migrations

Create a new migration:

```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:

```bash
alembic upgrade head
```

Rollback migration:

```bash
alembic downgrade -1
```

## Key Features

### Grading System

- Official grades: A+, A, A-, B+, B, B-, C+, C, C-, F
- NO D grade
- Configurable grade boundaries
- Configurable grade points

### Special Statuses

- **GNS** (Grade Not Submitted) - Lecturer hasn't submitted
- **DNA** (Did Not Attend) - Student didn't attend examination
- **DNS** (Did Not Submit) - Student attended but didn't submit paper

### Assessment Types

- Test
- Assignment
- Project
- Final Examination
- **NO Midterm**

### Result Workflow

1. Draft - Lecturer enters scores
2. Submitted - Lecturer submits results
3. Under Review - Examination officer reviewing
4. Rejected - Returned for correction
5. Approved - Verified and approved
6. Published - Available to students

## Security

- Passwords hashed with Argon2 (preferred) or bcrypt
- Role-based access control (RBAC)
- Service-layer permission enforcement
- Audit logging for all academic modifications
- SQL injection prevention via parameterized queries
- Environment variables for secrets

## Documentation

See the `docs/` directory for:

- Architecture documentation
- Database schema documentation
- Workflow documentation
- User guides
- API documentation

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is proprietary software. All rights reserved.

## Support

For support, please contact the development team or refer to the documentation.

## Changelog

### Version 1.0.0 (Unreleased)

- Initial project structure
- Database models and migrations
- Authentication system
- Basic UI framework
- Role-based navigation
