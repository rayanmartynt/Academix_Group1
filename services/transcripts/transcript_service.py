"""
Transcript generation service - official academic transcripts as PDF.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from database.models.student import Student
from database.models.course_result import CourseResult
from database.models.course_registration import CourseRegistration
from database.models.course import Course
from database.models.academic_session import AcademicSession
from database.models.semester import Semester
from database.models.institution import Institution
from database.models.transcript import Transcript
from services.results.calculation_engine import ResultCalculationEngine
from utils.exceptions import NotFoundError, ValidationError
import logging

logger = logging.getLogger(__name__)


class TranscriptService:
    """Generates official academic transcripts (PDF) and transcript records."""

    def __init__(self, session: Session):
        self.session = session
        self.engine = ResultCalculationEngine(session)

    def generate_transcript(self, student_id: int, output_path: str,
                            requested_by: int = None) -> Transcript:
        """Generate a PDF transcript for a student and record it."""
        student = self.session.query(Student).filter(Student.student_id == student_id).first()
        if not student:
            raise NotFoundError(f"Student {student_id} not found")

        # Collect published results grouped by session/semester
        results = self.session.query(CourseResult).join(
            CourseRegistration,
            CourseResult.registration_id == CourseRegistration.registration_id,
        ).filter(
            CourseRegistration.student_id == student_id,
            CourseResult.status == "Published",
        ).all()

        if not results:
            raise ValidationError("No published results available for transcript")

        rows = []
        total_credits = 0
        total_points = 0
        for r in results:
            reg = self.session.query(CourseRegistration).filter(
                CourseRegistration.registration_id == r.registration_id
            ).first()
            course = self.session.query(Course).filter(Course.course_id == reg.course_id).first()
            sess = self.session.query(AcademicSession).filter(
                AcademicSession.session_id == r.session_id).first()
            sem = self.session.query(Semester).filter(
                Semester.semester_id == r.semester_id).first()
            credits = r.credit_units or (course.credit_units if course else 0)
            points = credits * (r.grade_points or 0)
            total_credits += credits
            total_points += points
            rows.append([
                course.course_code if course else "?",
                course.title if course else "?",
                sess.name if sess else "?",
                sem.name if sem else "?",
                f"{r.total_score:.1f}" if r.total_score is not None else "-",
                r.grade_symbol or "-",
                str(credits),
            ])

        cgpa = total_points / total_credits if total_credits else 0.0
        ref = f"TRX-{student.student_number}-{datetime.utcnow().strftime('%Y%m%d')}"

        # Institution info
        institution = None
        if student.programme and student.programme.department and student.programme.department.faculty:
            institution = student.programme.department.faculty.institution

        self._build_pdf(student, institution, rows, cgpa, total_credits, output_path)

        transcript = Transcript(
            student_id=student_id,
            generated_by=requested_by or 0,
            type="Official",
            reference_number=ref,
            file_path=output_path,
        )
        self.session.add(transcript)
        self.session.commit()
        return transcript

    def _build_pdf(self, student, institution, rows, cgpa, total_credits, path):
        doc = SimpleDocTemplate(path, pagesize=A4,
                                leftMargin=20 * mm, rightMargin=20 * mm,
                                topMargin=20 * mm, bottomMargin=20 * mm)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("t", parent=styles["Title"], fontSize=16)
        story = []

        inst_name = institution.name if institution else "Academix Institution"
        story.append(Paragraph(inst_name, title_style))
        story.append(Paragraph("OFFICIAL ACADEMIC TRANSCRIPT", styles["Heading2"]))
        story.append(Spacer(1, 10))

        info = [
            ["Student:", f"{student.full_name} ({student.student_number})"],
            ["Programme:", student.programme.name if student.programme else "N/A"],
            ["Status:", student.status],
        ]
        t = Table(info, colWidths=[40 * mm, 120 * mm])
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 10)]))
        story.append(t)
        story.append(Spacer(1, 12))

        data = [["Code", "Course", "Session", "Semester", "Score", "Grade", "Cr."]] + rows
        table = Table(data, colWidths=[22 * mm, 62 * mm, 28 * mm, 26 * mm, 16 * mm, 14 * mm, 12 * mm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
            ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (-1, 0), (-1, -1), "CENTER"),
        ]))
        story.append(table)
        story.append(Spacer(1, 12))
        story.append(Paragraph(
            f"<b>CGPA:</b> {cgpa:.2f} &nbsp;&nbsp; <b>Total Credit Units:</b> {total_credits}",
            styles["Normal"]))
        story.append(Spacer(1, 20))
        story.append(Paragraph(
            "This transcript is generated electronically by Academix and is valid "
            "without signature unless institutional policy requires otherwise.",
            styles["Italic"]))
        doc.build(story)

    def get_student_transcripts(self, student_id: int) -> List[Transcript]:
        return self.session.query(Transcript).filter(
            Transcript.student_id == student_id
        ).order_by(Transcript.generated_at.desc()).all()
