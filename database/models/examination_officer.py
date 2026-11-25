"""
Examination Officer model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class ExaminationOfficer(Base):
    """
    Examination Officer profile model.
    """
    __tablename__ = "examination_officers"

    officer_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    staff_number = Column(String(50), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    title = Column(String(50), nullable=True)  # Mr, Mrs, Dr, Prof
    department_id = Column(BigInteger, ForeignKey("departments.department_id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="examination_officer")
    department = relationship("Department", back_populates="examination_officers", foreign_keys=[department_id])

    __table_args__ = (
        Index("ix_examination_officers_department", "department_id"),
    )

    def __repr__(self) -> str:
        return f"<ExaminationOfficer(officer_id={self.officer_id}, staff_number='{self.staff_number}', name='{self.first_name} {self.last_name}')>"

    @property
    def full_name(self) -> str:
        """Get the officer's full name."""
        return f"{self.title or ''} {self.first_name} {self.last_name}".strip()
