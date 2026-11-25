"""
Backup service - PostgreSQL dump/restore with BackupRecord tracking.
"""
import os
import subprocess
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from database.models.backup_record import BackupRecord
from config.settings import BACKUP_DIR
from utils.exceptions import DatabaseError
import logging

logger = logging.getLogger(__name__)


class BackupService:
    """Manages PostgreSQL logical backups via pg_dump."""

    def __init__(self, session: Session, db_url: str):
        self.session = session
        self.db_url = db_url  # postgresql://user:pass@host:port/db

    def _parse_url(self):
        # postgresql://user:pass@host:port/dbname
        from urllib.parse import urlparse
        u = urlparse(self.db_url)
        return {
            "user": u.username, "password": u.password,
            "host": u.hostname or "localhost", "port": u.port or 5432,
            "dbname": u.path.lstrip("/"),
        }

    def create_backup(self, created_by: int = None) -> BackupRecord:
        """Run pg_dump and record the backup."""
        Path(BACKUP_DIR).mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"academix_backup_{ts}.sql"
        filepath = os.path.join(BACKUP_DIR, filename)

        cfg = self._parse_url()
        env = dict(os.environ, PGPASSWORD=cfg["password"] or "")
        cmd = [
            "pg_dump", "-h", cfg["host"], "-p", str(cfg["port"]),
            "-U", cfg["user"], "-d", cfg["dbname"],
            "-f", filepath, "--no-owner", "--no-privileges",
        ]
        try:
            subprocess.run(cmd, env=env, check=True, capture_output=True, text=True, timeout=300)
        except FileNotFoundError:
            raise DatabaseError("pg_dump not found. Install PostgreSQL client tools.")
        except subprocess.CalledProcessError as e:
            raise DatabaseError(f"Backup failed: {e.stderr.strip()[:300]}")

        size = os.path.getsize(filepath)
        record = BackupRecord(
            file_path=filepath, file_size=size,
            created_by=created_by,
            created_at=datetime.utcnow(),
            description=f"Full backup {ts}",
        )
        self.session.add(record)
        self.session.commit()
        logger.info(f"Backup created: {filepath} ({size} bytes)")
        return record

    def list_backups(self) -> list:
        return self.session.query(BackupRecord).order_by(
            BackupRecord.created_at.desc()).all()
