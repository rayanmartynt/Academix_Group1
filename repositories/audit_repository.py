"""
Audit repository for audit log operations.
"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from database.models.audit_log import AuditLog
from repositories.base_repository import BaseRepository


class AuditRepository(BaseRepository[AuditLog]):
    """
    Repository for AuditLog model operations.
    """

    def __init__(self, session: Session):
        super().__init__(AuditLog, session)

    def get_by_user(self, user_id: int, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        """Get all audit logs for a user."""
        return self.session.query(AuditLog).filter(AuditLog.user_id == user_id).order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()

    def get_by_action(self, action: str, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        """Get all audit logs for a specific action."""
        return self.session.query(AuditLog).filter(AuditLog.action == action).order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()

    def get_by_entity(self, entity_type: str, entity_id: Optional[int] = None, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        """Get all audit logs for an entity."""
        query = self.session.query(AuditLog).filter(AuditLog.entity_type == entity_type)
        if entity_id:
            query = query.filter(AuditLog.entity_id == entity_id)
        return query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()

    def get_by_date_range(self, start_date: datetime, end_date: datetime, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        """Get all audit logs within a date range."""
        return self.session.query(AuditLog).filter(
            AuditLog.timestamp >= start_date,
            AuditLog.timestamp <= end_date
        ).order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()

    def create_log(
        self,
        user_id: Optional[int],
        username: Optional[str],
        role: Optional[str],
        action: str,
        entity_type: str,
        entity_id: Optional[int],
        previous_value: Optional[str],
        new_value: Optional[str],
        reason: Optional[str],
        ip_address: Optional[str],
        user_agent: Optional[str]
    ) -> AuditLog:
        """Create a new audit log entry."""
        audit_log = AuditLog(
            user_id=user_id,
            username=username,
            role=role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            previous_value=previous_value,
            new_value=new_value,
            reason=reason,
            ip_address=ip_address,
            user_agent=user_agent,
            timestamp=datetime.utcnow()
        )
        return self.create(audit_log)
