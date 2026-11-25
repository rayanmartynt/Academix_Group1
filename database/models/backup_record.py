"""
Backup Record model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, BigInteger as BigInt, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from config.database import Base


class BackupRecord(Base):
    """
    Database backup record.
    """
    __tablename__ = "backup_records"

    backup_id = Column(BigInteger, primary_key=True, autoincrement=True)
    file_path = Column(String(500), nullable=False)
    file_size = Column(BigInt, nullable=True)
    created_by = Column(BigInteger, ForeignKey("users.user_id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    description = Column(String(500), nullable=True)

    # Relationships
    created_by_user = relationship("User", back_populates="backup_records")

    def __repr__(self) -> str:
        return f"<BackupRecord(backup_id={self.backup_id}, file_path='{self.file_path}', created_at={self.created_at})>"

    def get_file_size_mb(self) -> float:
        """Get file size in megabytes."""
        if self.file_size:
            return self.file_size / (1024 * 1024)
        return 0.0
