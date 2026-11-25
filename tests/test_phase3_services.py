"""
Test script for Phase 3 services.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.database import get_session, engine, Base
import database.models
from services.academic_structure.structure_service import AcademicStructureService
from services.students.student_service import StudentService
from services.lecturers.lecturer_service import LecturerService
from services.courses.course_service import CourseService
from services.registration.registration_service import CourseRegistrationService
from services.authentication.password_service import PasswordService
from database.models.user import User
from database.models.student import Student
from database.models.lecturer import Lecturer
from database.models.examination_officer import ExaminationOfficer
from database.models.institution import Institution
from database.models.faculty import Faculty
from database.models.department import Department
from database.models.programme import Programme
from database.models.academic_level import AcademicLevel
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.course import Course
from database.models.course_registration import CourseRegistration
import logging

logger = logging.getLogger(__name__)


def create_test_data():
    """Create test data for Phase 3."""
    print("Creating test data...")
    
    with get_session() as session:
        # Create institution
        institution_code = "TEST_PHASE3"
        existing_institution = session.query(Institution).filter(Institution.code == institution_code).first()
        if existing_institution:
            institution = existing_institution
        else:
            institution = Institution(
                name="Test University",
                code=institution_code,
                address="123 Test Street",
                phone="+1234567890",
                email="test@university.edu"
            )
            session.add(institution)
            session.commit()
        print(f"✓ Created institution: {institution.name}")
        
        # Create academic structure service
        structure_service = AcademicStructureService(session)
        
        # Create faculty
        faculty_code = "SCI_PHASE3"
        existing_faculty = session.query(Faculty).filter(Faculty.code == faculty_code).first()
        if existing_faculty:
            faculty = existing_faculty
        else:
            faculty = structure_service.create_faculty({
                "name": "Faculty of Science",
                "code": faculty_code,
                "institution_id": institution.institution_id
            })
        print(f"✓ Created faculty: {faculty.name}")
        
        # Create department
        dept_code = "CS_PHASE3"
        existing_dept = session.query(Department).filter(
            Department.faculty_id == faculty.faculty_id,
            Department.code == dept_code
        ).first()
        if existing_dept:
            department = existing_dept
        else:
            department = structure_service.create_department({
                "name": "Computer Science",
                "code": dept_code,
                "faculty_id": faculty.faculty_id
            })
        print(f"✓ Created department: {department.name}")
        
        # Create programme
        prog_code = "BSC-CS_PHASE3"
        existing_prog = session.query(Programme).filter(
            Programme.department_id == department.department_id,
            Programme.code == prog_code
        ).first()
        if existing_prog:
            programme = existing_prog
        else:
            programme = structure_service.create_programme({
                "name": "BSc Computer Science",
                "code": prog_code,
                "department_id": department.department_id,
                "duration_years": 4
            })
        print(f"✓ Created programme: {programme.name}")
        
        # Create academic level
        existing_level = session.query(AcademicLevel).filter(
            AcademicLevel.programme_id == programme.programme_id,
            AcademicLevel.level_number == 100
        ).first()
        if existing_level:
            level = existing_level
        else:
            level = structure_service.create_level({
                "level_number": 100,
                "name": "Year 1",
                "programme_id": programme.programme_id
            })
        print(f"✓ Created level: {level.name}")
        
        # Create academic session
        session_name = "2025/2026_PHASE3"
        existing_session = session.query(AcademicSession).filter(AcademicSession.name == session_name).first()
        if existing_session:
            session_obj = existing_session
        else:
            session_obj = structure_service.create_session({
                "name": session_name,
                "institution_id": institution.institution_id,
                "start_date": "2025-09-01",
                "end_date": "2026-06-30"
            })
        print(f"✓ Created session: {session_obj.name}")
        
        # Create semester
        existing_semester = session.query(Semester).filter(
            Semester.session_id == session_obj.session_id,
            Semester.number == 1
        ).first()
        if existing_semester:
            semester = existing_semester
        else:
            semester = structure_service.create_semester({
                "name": "First Semester",
                "number": 1,
                "session_id": session_obj.session_id,
                "start_date": "2025-09-01",
                "end_date": "2026-01-31"
            })
        print(f"✓ Created semester: {semester.name}")
        
        # Create users
        password_service = PasswordService()
        
        # Admin user
        admin_username = "admin_phase3"
        existing_admin = session.query(User).filter(User.username == admin_username).first()
        if existing_admin:
            admin_user = existing_admin
        else:
            admin_user = User(
                username=admin_username,
                email="admin_phase3@test.edu",
                password_hash=password_service.hash_password("Admin123!"),
                role="Administrator",
                is_active=True
            )
            session.add(admin_user)
            session.commit()
        print(f"✓ Created admin user: {admin_user.username}")
        
        # Lecturer user
        lecturer_username = "lecturer_phase3"
        existing_lecturer_user = session.query(User).filter(User.username == lecturer_username).first()
        if existing_lecturer_user:
            lecturer_user = existing_lecturer_user
        else:
            lecturer_user = User(
                username=lecturer_username,
                email="lecturer_phase3@test.edu",
                password_hash=password_service.hash_password("Lecturer123!"),
                role="Lecturer",
                is_active=True
            )
            session.add(lecturer_user)
            session.commit()
        print(f"✓ Created lecturer user: {lecturer_user.username}")
        
        # Student user
        student_username = "student_phase3"
        existing_student_user = session.query(User).filter(User.username == student_username).first()
        if existing_student_user:
            student_user = existing_student_user
        else:
            student_user = User(
                username=student_username,
                email="student_phase3@test.edu",
                password_hash=password_service.hash_password("Student123!"),
                role="Student",
                is_active=True
            )
            session.add(student_user)
            session.commit()
        print(f"✓ Created student user: {student_user.username}")
        
        # Create lecturer profile
        lecturer_service = LecturerService(session)
        existing_lecturer = session.query(Lecturer).filter(Lecturer.staff_number == "L001_PHASE3").first()
        if existing_lecturer:
            lecturer = existing_lecturer
        else:
            lecturer = lecturer_service.create_lecturer({
                "staff_number": "L001_PHASE3",
                "first_name": "John",
                "last_name": "Doe",
                "email": "lecturer_phase3@test.edu",
                "username": "lecturer_phase3",
                "department_id": department.department_id,
                "title": "Dr",
                "qualification": "PhD Computer Science"
            }, password="Lecturer123!", user_id=lecturer_user.user_id)
        print(f"✓ Created lecturer: {lecturer.full_name}")
        
        # Create student profile
        student_service = StudentService(session)
        existing_student = session.query(Student).filter(Student.student_number == "S001_PHASE3").first()
        if existing_student:
            student = existing_student
        else:
            student = student_service.create_student({
                "student_number": "S001_PHASE3",
                "first_name": "Jane",
                "last_name": "Smith",
                "email": "student_phase3@test.edu",
                "username": "student_phase3",
                "programme_id": programme.programme_id,
                "level_id": level.level_id,
                "admission_year": 2025,
                "current_level": 100,
                "status": "Active"
            }, password="Student123!", user_id=student_user.user_id)
        print(f"✓ Created student: {student.full_name}")
        
        # Create course service
        course_service = CourseService(session)
        
        # Create course
        course_code = "CS101_PHASE3"
        existing_course = session.query(Course).filter(Course.course_code == course_code).first()
        if existing_course:
            course = existing_course
        else:
            course = course_service.create_course({
                "course_code": course_code,
                "title": "Introduction to Programming",
                "description": "Basic programming concepts",
                "credit_units": 3,
                "faculty_id": faculty.faculty_id,
                "department_id": department.department_id,
                "programme_id": programme.programme_id,
                "level_id": level.level_id,
                "status": "Active"
            })
        print(f"✓ Created course: {course.course_code} - {course.title}")
        
        # Create another course
        course2_code = "CS102_PHASE3"
        existing_course2 = session.query(Course).filter(Course.course_code == course2_code).first()
        if existing_course2:
            course2 = existing_course2
        else:
            course2 = course_service.create_course({
                "course_code": course2_code,
                "title": "Data Structures",
                "description": "Advanced data structures",
                "credit_units": 3,
                "faculty_id": faculty.faculty_id,
                "department_id": department.department_id,
                "programme_id": programme.programme_id,
                "level_id": level.level_id,
                "status": "Active"
            })
        print(f"✓ Created course: {course2.course_code} - {course2.title}")
        
        # Register student for course
        registration_service = CourseRegistrationService(session)
        existing_reg = session.query(CourseRegistration).filter(
            CourseRegistration.student_id == student.student_id,
            CourseRegistration.course_id == course.course_id,
            CourseRegistration.session_id == session_obj.session_id,
            CourseRegistration.semester_id == semester.semester_id
        ).first()
        if existing_reg:
            registration = existing_reg
        else:
            registration = registration_service.register_student(
                student_id=student.student_id,
                course_id=course.course_id,
                session_id=session_obj.session_id,
                semester_id=semester.semester_id
            )
        print(f"✓ Registered student for course: {registration.registration_id}")
        
        # Register student for second course
        existing_reg2 = session.query(CourseRegistration).filter(
            CourseRegistration.student_id == student.student_id,
            CourseRegistration.course_id == course2.course_id,
            CourseRegistration.session_id == session_obj.session_id,
            CourseRegistration.semester_id == semester.semester_id
        ).first()
        if existing_reg2:
            registration2 = existing_reg2
        else:
            registration2 = registration_service.register_student(
                student_id=student.student_id,
                course_id=course2.course_id,
                session_id=session_obj.session_id,
                semester_id=semester.semester_id
            )
        print(f"✓ Registered student for course: {registration2.registration_id}")
        
        return {
            "institution_id": institution.institution_id,
            "faculty_id": faculty.faculty_id,
            "department_id": department.department_id,
            "programme_id": programme.programme_id,
            "level_id": level.level_id,
            "session_id": session_obj.session_id,
            "semester_id": semester.semester_id,
            "admin_user_id": admin_user.user_id,
            "lecturer_user_id": lecturer_user.user_id,
            "student_user_id": student_user.user_id,
            "lecturer_id": lecturer.lecturer_id,
            "student_id": student.student_id,
            "course_id": course.course_id,
            "course2_id": course2.course_id,
            "registration_id": registration.registration_id,
            "registration2_id": registration2.registration_id
        }


def test_services():
    """Test the services."""
    print("\n" + "=" * 60)
    print("Testing Phase 3 Services")
    print("=" * 60)
    
    # Create test data
    test_data = create_test_data()
    
    # Get IDs from test data
    faculty_id = test_data["faculty_id"]
    department_id = test_data["department_id"]
    programme_id = test_data["programme_id"]
    level_id = test_data["level_id"]
    session_id = test_data["session_id"]
    semester_id = test_data["semester_id"]
    admin_user_id = test_data["admin_user_id"]
    lecturer_user_id = test_data["lecturer_user_id"]
    student_user_id = test_data["student_user_id"]
    lecturer_id = test_data["lecturer_id"]
    student_id = test_data["student_id"]
    course_id = test_data["course_id"]
    course2_id = test_data["course2_id"]
    registration_id = test_data["registration_id"]
    registration2_id = test_data["registration2_id"]
    
    print("\n" + "=" * 60)
    print("Testing Academic Structure Service")
    print("=" * 60)
    
    with get_session() as session:
        structure_service = AcademicStructureService(session)
        
        # Test faculty operations
        faculties = structure_service.get_all_faculties()
        print(f"✓ Found {len(faculties)} faculties")
        
        # Test department operations
        departments = structure_service.get_departments_by_faculty(faculty_id)
        print(f"✓ Found {len(departments)} departments in faculty")
        
        # Test programme operations
        programmes = structure_service.get_programmes_by_department(department_id)
        print(f"✓ Found {len(programmes)} programmes in department")
        
        # Test level operations
        levels = structure_service.get_levels_by_programme(programme_id)
        print(f"✓ Found {len(levels)} levels in programme")
        
        # Test session operations
        sessions = structure_service.get_all_sessions()
        print(f"✓ Found {len(sessions)} academic sessions")
        
        current_session = structure_service.get_current_session()
        print(f"✓ Current session: {current_session.name if current_session else 'None'}")
        
        # Test semester operations
        semesters = structure_service.get_semesters_by_session(session_id)
        print(f"✓ Found {len(semesters)} semesters in session")
        
        current_semester = structure_service.get_current_semester()
        print(f"✓ Current semester: {current_semester.name if current_semester else 'None'}")
    
    print("\n" + "=" * 60)
    print("Testing Student Service")
    print("=" * 60)
    
    with get_session() as session:
        student_service = StudentService(session)
        
        # Test student retrieval
        student = student_service.get_student(student_id)
        print(f"✓ Retrieved student: {student.full_name}")
        
        # Test student search
        students = student_service.search_students("Jane")
        print(f"✓ Found {len(students)} students matching 'Jane'")
        
        # Test student filtering
        active_students = student_service.filter_students(status="Active")
        print(f"✓ Found {len(active_students)} active students")
        
        # Test student count
        count = student_service.get_student_count()
        print(f"✓ Total students: {count}")
        
        active_count = student_service.get_active_student_count()
        print(f"✓ Active students: {active_count}")
    
    print("\n" + "=" * 60)
    print("Testing Lecturer Service")
    print("=" * 60)
    
    with get_session() as session:
        lecturer_service = LecturerService(session)
        
        # Test lecturer retrieval
        lecturer = lecturer_service.get_lecturer(lecturer_id)
        print(f"✓ Retrieved lecturer: {lecturer.full_name}")
        
        # Test lecturer search
        lecturers = lecturer_service.search_lecturers("John")
        print(f"✓ Found {len(lecturers)} lecturers matching 'John'")
        
        # Test lecturer count
        count = lecturer_service.get_lecturer_count()
        print(f"✓ Total lecturers: {count}")
        
        # Test course assignment
        assignment = lecturer_service.assign_course(
            lecturer_id=lecturer_id,
            course_id=course_id,
            session_id=session_id,
            semester_id=semester_id,
            assigned_by=admin_user_id
        )
        print(f"✓ Assigned course to lecturer: {assignment['course'].course_code}")
        
        # Test get assigned courses
        assigned_courses = lecturer_service.get_assigned_courses(lecturer_id)
        print(f"✓ Lecturer has {len(assigned_courses)} assigned courses")
    
    print("\n" + "=" * 60)
    print("Testing Course Service")
    print("=" * 60)
    
    with get_session() as session:
        course_service = CourseService(session)
        
        # Test course retrieval
        course = course_service.get_course(course_id)
        print(f"✓ Retrieved course: {course.course_code} - {course.title}")
        
        # Test course search
        courses = course_service.search_courses("CS101_PHASE3")
        print(f"✓ Found {len(courses)} courses matching 'CS101_PHASE3'")
        
        # Test course filtering
        active_courses = course_service.filter_courses(status="Active")
        print(f"✓ Found {len(active_courses)} active courses")
        
        # Test course count
        count = course_service.get_course_count()
        print(f"✓ Total courses: {count}")
        
        active_count = course_service.get_active_course_count()
        print(f"✓ Active courses: {active_count}")
        
        # Test course performance
        performance = course_service.get_course_performance(course_id)
        print(f"✓ Course performance: {performance['total_registrations']} registrations, {performance['total_results']} results")
        
        # Test prerequisites
        course_service.add_prerequisite(course2_id, course_id)
        prerequisites = course_service.get_prerequisites(course2_id)
        print(f"✓ Course has {len(prerequisites)} prerequisites")
    
    print("\n" + "=" * 60)
    print("Testing Registration Service")
    print("=" * 60)
    
    with get_session() as session:
        registration_service = CourseRegistrationService(session)
        
        # Test registration retrieval
        registration = registration_service.get_registration(registration_id)
        print(f"✓ Retrieved registration: {registration.registration_id}")
        
        # Test student registrations
        student_regs = registration_service.get_student_registrations(student_id)
        print(f"✓ Student has {len(student_regs)} registrations")
        
        # Test course registrations
        course_regs = registration_service.get_course_registrations(course_id)
        print(f"✓ Course has {len(course_regs)} registrations")
        
        # Test session registrations
        session_regs = registration_service.get_session_registrations(session_id, semester_id)
        print(f"✓ Session/Semester has {len(session_regs)} registrations")
        
        # Test enrollment count
        enrollment = registration_service.get_enrollment_count(course_id, session_id, semester_id)
        print(f"✓ Course enrollment: {enrollment} students")
        
        # Test credit load
        credit_load = registration_service.get_student_credit_load(student_id, session_id, semester_id)
        print(f"✓ Student credit load: {credit_load} credits")
        
        # Test course roster
        roster = registration_service.get_course_roster(course_id, session_id, semester_id)
        print(f"✓ Course roster: {len(roster)} students")
    
    print("\n" + "=" * 60)
    print("Phase 3 Services Test PASSED!")
    print("=" * 60)


def main():
    """Main test function."""
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    
    # Run tests
    test_services()


if __name__ == "__main__":
    main()
