"""
Create a user account from the command line.

Usage:
    python scripts/create_user.py --username jdoe --email jdoe@uni.edu --role Student --password secret123
    python scripts/create_user.py --username jdoe --email jdoe@uni.edu --role Student --password secret123 --student-number STU001 --first-name John --last-name Doe --programme-id 1 --level-id 1 --admission-year 2024
"""
import argparse
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.database import get_session
from services.authentication.password_service import PasswordService
from database.models.user import User
from database.models.student import Student
from database.models.lecturer import Lecturer
from database.models.examination_officer import ExaminationOfficer

VALID_ROLES = ["Administrator", "ExaminationOfficer", "Lecturer", "Student"]


def main():
    parser = argparse.ArgumentParser(description="Create an Academix user account")
    parser.add_argument("--username", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", required=True, choices=VALID_ROLES)
    parser.add_argument("--password", required=True)
    # Student fields
    parser.add_argument("--student-number")
    parser.add_argument("--first-name")
    parser.add_argument("--last-name")
    parser.add_argument("--other-names")
    parser.add_argument("--programme-id", type=int)
    parser.add_argument("--level-id", type=int)
    parser.add_argument("--admission-year", type=int)
    # Lecturer/officer fields
    parser.add_argument("--first-name-lecturer")
    parser.add_argument("--last-name-lecturer")
    parser.add_argument("--employee-number")
    args = parser.parse_args()

    pwd = PasswordService()
    ok, err = pwd.is_strong_password(args.password)
    if not ok:
        print(f"Weak password: {err}")
        sys.exit(1)

    with get_session() as session:
        if session.query(User).filter(User.username == args.username).first():
            print(f"Username '{args.username}' already exists")
            sys.exit(1)
        if session.query(User).filter(User.email == args.email).first():
            print(f"Email '{args.email}' already exists")
            sys.exit(1)

        user = User(
            username=args.username,
            email=args.email,
            password_hash=pwd.hash_password(args.password),
            role=args.role,
            is_active=True,
        )
        session.add(user)
        session.flush()  # get user_id

        if args.role == "Student":
            if not args.student_number or not args.first_name or not args.last_name:
                print("Student role requires --student-number, --first-name, --last-name")
                sys.exit(1)
            student = Student(
                user_id=user.user_id,
                student_number=args.student_number,
                first_name=args.first_name,
                last_name=args.last_name,
                other_names=args.other_names,
                programme_id=args.programme_id,
                level_id=args.level_id,
                admission_year=args.admission_year,
            )
            session.add(student)
            print(f"Student profile created (ID pending commit)")

        elif args.role == "Lecturer":
            first = args.first_name_lecturer or args.first_name or args.username
            last = args.last_name_lecturer or args.last_name or ""
            staff_no = args.employee_number or f"EMP-{user.user_id:05d}"
            lec = Lecturer(user_id=user.user_id, staff_number=staff_no,
                           first_name=first, last_name=last)
            session.add(lec)

        elif args.role == "ExaminationOfficer":
            first = args.first_name_lecturer or args.first_name or args.username
            last = args.last_name_lecturer or args.last_name or ""
            staff_no = args.employee_number or f"OFF-{user.user_id:05d}"
            off = ExaminationOfficer(user_id=user.user_id, staff_number=staff_no,
                                     first_name=first, last_name=last)
            session.add(off)

        session.commit()
        print(f"User '{args.username}' created with role {args.role} (user_id={user.user_id})")


if __name__ == "__main__":
    main()
