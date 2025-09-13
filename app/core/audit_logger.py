from sqlalchemy.orm import Session
from app.db.models import AuditLog, User
from app.core.session_manager import session_manager

class AuditLogger:
    def __init__(self, session: Session):
        self.session = session

    def log_event(self, action: str, details: str = None, user: User = None):
        """Logs an audit event."""
        if user is None:
            user = session_manager.get_current_user()

        audit_log_entry = AuditLog(
            user_id=user.id if user else None,
            action=action,
            details=details
        )
        self.session.add(audit_log_entry)
        self.session.commit()

# This will be instantiated and passed a session where needed
# For example: audit_logger = AuditLogger(db_session)