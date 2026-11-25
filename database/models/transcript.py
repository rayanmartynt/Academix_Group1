"""
Transcript model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from config.database import Base


class Transcript(Base):
    """
    Transcript generation record.
    """
    __tablename__ = "transcripts"

    transcript_id = Column(BigInteger, primary_key=True, autoincrement=True)
    student_id = Column(BigInteger, ForeignKey("students.student_id"), nullable=False)
    generated_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    type = Column(String(50), nullable=False)  # Unofficial, Official
    reference_number = Column(String(50), nullable=True)
    file_path = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    student = relationship("Student", back_populates="transcripts")

    def __repr__(self) -> str:
        return f"<Transcript(transcript_id={self.transcript_id}, type='{self.type}', reference='{self.reference_number}')>"

    def is_official(self) -> bool:
        """Check if transcript is official."""
        return self.type == "Official"

    def is_unofficial(self) -> bool:
        """Check if transcript is unofficial."""
        return self.type == "Unofficial"
