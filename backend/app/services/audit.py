"""
Audit Logging Service for TeamPanel.
Handles audit trail for all mutations and important actions.
"""
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.user import User

if TYPE_CHECKING:
    from sqlalchemy.sql import Select


class AuditAction:
    """Standard audit action types."""
    # Auth actions
    LOGIN = "auth.login"
    LOGOUT = "auth.logout"
    TOKEN_REFRESH = "auth.token_refresh"
    PASSWORD_CHANGE = "auth.password_change"
    
    # User actions
    USER_CREATE = "user.create"
    USER_UPDATE = "user.update"
    USER_DELETE = "user.delete"
    USER_ACTIVATE = "user.activate"
    USER_DEACTIVATE = "user.deactivate"
    
    # Project actions
    PROJECT_CREATE = "project.create"
    PROJECT_UPDATE = "project.update"
    PROJECT_DELETE = "project.delete"
    PROJECT_ACCESS_GRANT = "project.access_grant"
    PROJECT_ACCESS_REVOKE = "project.access_revoke"
    
    # Task actions
    TASK_CREATE = "task.create"
    TASK_UPDATE = "task.update"
    TASK_DELETE = "task.delete"
    TASK_ASSIGN = "task.assign"
    TASK_STATUS_CHANGE = "task.status_change"
    
    # Compensation actions
    COMPENSATION_CREATE = "compensation.create"
    COMPENSATION_UPDATE = "compensation.update"
    COMPENSATION_DELETE = "compensation.delete"
    COMPENSATION_SUBMIT = "compensation.submit"
    COMPENSATION_APPROVE = "compensation.approve"
    COMPENSATION_REJECT = "compensation.reject"
    COMPENSATION_CANCEL = "compensation.cancel"
    COMPENSATION_PAY = "compensation.pay"
    
    # Report actions
    REPORT_CREATE = "report.create"
    REPORT_UPDATE = "report.update"
    REPORT_DELETE = "report.delete"
    REPORT_SUBMIT = "report.submit"
    REPORT_APPROVE = "report.approve"
    REPORT_REJECT = "report.reject"
    REPORT_RETURN = "report.return"
    
    # TimeLog actions
    TIMELOG_CREATE = "timelog.create"
    TIMELOG_UPDATE = "timelog.update"
    TIMELOG_DELETE = "timelog.delete"
    
    # Salary actions
    SALARY_CREATE = "salary.create"
    SALARY_UPDATE = "salary.update"
    SALARY_DELETE = "salary.delete"
    
    # Role actions
    ROLE_ASSIGN = "role.assign"
    ROLE_REVOKE = "role.revoke"


class AuditLog:
    """
    Audit log entry model (not a SQLAlchemy model, used for creating entries).
    
    For actual storage, we use the existing CompensationAudit model
    or create a general AuditLog model.
    """
    
    def __init__(
        self,
        action: str,
        user_id: int,
        resource_type: str,
        resource_id: Optional[int] = None,
        payload: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        self.action = action
        self.user_id = user_id
        self.resource_type = resource_type
        self.resource_id = resource_id
        self.payload = payload or {}
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "action": self.action,
            "user_id": self.user_id,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "payload": self.payload,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "timestamp": self.timestamp.isoformat(),
        }


class AuditService:
    """
    Service for handling audit logging.
    
    All mutations and important actions should be logged for:
    - Security auditing
    - Compliance
    - Debugging
    - Activity tracking
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def log(
        self,
        action: str,
        user: User,
        resource_type: str,
        resource_id: Optional[int] = None,
        payload: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> None:
        """
        Create an audit log entry.
        
        Args:
            action: The action performed (use AuditAction constants)
            user: The user who performed the action
            resource_type: Type of resource affected
            resource_id: ID of the resource affected
            payload: Additional data about the action
            ip_address: IP address of the request
            user_agent: User agent string
        """
        audit_entry = {
            "action": action,
            "user_id": user.id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "payload": payload,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "timestamp": datetime.utcnow(),
        }
        
        # Store in a general audit log table
        # For now, we'll use a simple approach - in production,
        # you might want a dedicated AuditLog model
        self._store_audit_entry(audit_entry)
    
    def _store_audit_entry(self, entry: Dict[str, Any]) -> None:
        """
        Store audit entry in database.
        
        This uses a dynamic approach to store in appropriate audit table
        based on resource type, or in a general audit log.
        """
        from sqlalchemy import text
        
        # Create general audit log entry
        # In a real implementation, you'd have a dedicated AuditLog model
        query = text("""
            INSERT INTO audit_logs (
                action, user_id, resource_type, resource_id, 
                payload, ip_address, user_agent, created_at
            ) VALUES (
                :action, :user_id, :resource_type, :resource_id,
                :payload, :ip_address, :user_agent, :created_at
            )
        """)
        
        try:
            self.db.execute(
                query,
                {
                    "action": entry["action"],
                    "user_id": entry["user_id"],
                    "resource_type": entry["resource_type"],
                    "resource_id": entry.get("resource_id"),
                    "payload": entry.get("payload"),
                    "ip_address": entry.get("ip_address"),
                    "user_agent": entry.get("user_agent"),
                    "created_at": entry["timestamp"],
                }
            )
            self.db.commit()
        except Exception:
            # Don't fail the operation if audit logging fails
            self.db.rollback()
    
    def log_auth_action(
        self,
        action: str,
        user: User,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log authentication-related actions."""
        self.log(
            action=action,
            user=user,
            resource_type="auth",
            resource_id=user.id,
            payload=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    def log_resource_action(
        self,
        action: str,
        user: User,
        resource_type: str,
        resource_id: int,
        changes: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> None:
        """
        Log resource mutation actions.
        
        Args:
            action: The action performed
            user: The user who performed the action
            resource_type: Type of resource (e.g., 'compensation', 'task')
            resource_id: ID of the resource
            changes: Dictionary of changes made
            ip_address: IP address of the request
            user_agent: User agent string
        """
        self.log(
            action=action,
            user=user,
            resource_type=resource_type,
            resource_id=resource_id,
            payload={"changes": changes} if changes else None,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    def get_user_audit_logs(
        self,
        user_id: int,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get audit logs for a specific user."""
        from sqlalchemy import text
        
        query = text("""
            SELECT * FROM audit_logs 
            WHERE user_id = :user_id 
            ORDER BY created_at DESC 
            LIMIT :limit OFFSET :offset
        """)
        
        result = self.db.execute(query, {
            "user_id": user_id,
            "limit": limit,
            "offset": offset
        })
        
        return [dict(row._mapping) for row in result]
    
    def get_resource_audit_logs(
        self,
        resource_type: str,
        resource_id: int,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get audit logs for a specific resource."""
        from sqlalchemy import text
        
        query = text("""
            SELECT * FROM audit_logs 
            WHERE resource_type = :resource_type AND resource_id = :resource_id
            ORDER BY created_at DESC 
            LIMIT :limit OFFSET :offset
        """)
        
        result = self.db.execute(query, {
            "resource_type": resource_type,
            "resource_id": resource_id,
            "limit": limit,
            "offset": offset
        })
        
        return [dict(row._mapping) for row in result]
    
    def get_recent_audit_logs(
        self,
        limit: int = 100,
        action_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get recent audit logs, optionally filtered by action."""
        from sqlalchemy import text
        
        if action_filter:
            query = text("""
                SELECT * FROM audit_logs 
                WHERE action LIKE :action_filter
                ORDER BY created_at DESC 
                LIMIT :limit
            """)
            params = {"action_filter": f"%{action_filter}%", "limit": limit}
        else:
            query = text("""
                SELECT * FROM audit_logs 
                ORDER BY created_at DESC 
                LIMIT :limit
            """)
            params = {"limit": limit}
        
        result = self.db.execute(query, params)
        
        return [dict(row._mapping) for row in result]


def create_audit_table(db: Session) -> None:
    """
    Create the audit_logs table if it doesn't exist.
    
    This should be run during database initialization.
    """
    from sqlalchemy import text
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        action VARCHAR(100) NOT NULL,
        user_id INTEGER NOT NULL,
        resource_type VARCHAR(50) NOT NULL,
        resource_id INTEGER,
        payload JSON,
        ip_address VARCHAR(45),
        user_agent TEXT,
        created_at DATETIME NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    
    CREATE INDEX IF NOT EXISTS ix_audit_logs_user_id ON audit_logs(user_id);
    CREATE INDEX IF NOT EXISTS ix_audit_logs_resource ON audit_logs(resource_type, resource_id);
    CREATE INDEX IF NOT EXISTS ix_audit_logs_action ON audit_logs(action);
    CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs(created_at);
    """
    
    db.execute(text(create_table_sql))
    db.commit()
