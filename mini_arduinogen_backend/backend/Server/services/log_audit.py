from sqlalchemy.orm import Session
from backend.Server.core.models import AuditLog


#// Create an audit log entry.
def log_audit(db: Session, user_id: str, action: str, details: str = "") -> None:
    db.add(AuditLog(user_id=str(user_id), action=action, detail=details))