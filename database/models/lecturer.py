"""
Lecturer model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class Lecturer(Base):
    """
    Lecturer profile model.
    """
    __tablename__ = "lecturers"

    lecturer_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    staff_number = Column(String(50), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    other_names = Column(String(100), nullable=True)
    department_id = Column(BigInteger, ForeignKey("departments.department_id"), nullable=True)
    title = Column(String(50), nullable=True)  # Mr, Mrs, Dr, Prof
    qualification = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="lecturer")
    department = relationship("Department", back_populates="lecturers", foreign_keys=[department_id])
    course_assignments = relationship("LecturerCourseAssignment", back_populates="lecturer", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_lecturers_department", "department_id"),
    )

    def __repr__(self) -> str:
        return f"<Lecturer(lecturer_id={self.lecturer_id}, staff_number='{self.staff_number}', name='{self.first_name} {self.last_name}')>"

    @property
    def full_name(self) -> str:
        """Get the lecturer's full name."""
        if self.other_names:
            return f"{self.title or ''} {self.first_name} {self.other_names} {self.last_name}".strip()
        return f"{self.title or ''} {self.first_name} {self.last_name}".strip()
