"""
System Setting model.
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, UniqueConstraint
from config.database import Base


class SystemSetting(Base):
    """
    System-wide configuration settings.
    """
    __tablename__ = "system_settings"

    setting_id = Column(BigInteger, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(String(1000), nullable=True)
    description = Column(String(500), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    updated_by = Column(BigInteger, nullable=True)

    def __repr__(self) -> str:
        return f"<SystemSetting(setting_id={self.setting_id}, key='{self.key}', value='{self.value}')>"

    def get_value(self) -> str:
        """Get the setting value."""
        return self.value or ""

    def set_value(self, value: str) -> None:
        """Set the setting value."""
        self.value = value
        self.updated_at = datetime.utcnow()
