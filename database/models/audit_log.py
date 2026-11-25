"""
Audit Log model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from config.database import Base


class AuditLog(Base):
    """
    Audit log for tracking all system actions.
    Non-editable through normal application functionality.
    """
    __tablename__ = "audit_logs"

    audit_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.user_id"), nullable=True)
    username = Column(String(50), nullable=True)
    role = Column(String(50), nullable=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(BigInteger, nullable=True)
    previous_value = Column(String(5000), nullable=True)  # JSON string
    new_value = Column(String(5000), nullable=True)  # JSON string
    reason = Column(String(1000), nullable=True)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("ix_audit_logs_user", "user_id"),
        Index("ix_audit_logs_entity", "entity_type", "entity_id"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog(audit_id={self.audit_id}, action='{self.action}', entity='{self.entity_type}', timestamp={self.timestamp})>"
