"""
TeamPanel Models Package.

This package contains all SQLAlchemy models for the TeamPanel application.
Import all models here to ensure they are registered with the Base metadata.
"""

from app.models.user import User, Role, UserProjectAccess, RoleName, AccessLevel, user_role, AuditLog
from app.models.project import Project, ProjectMember
from app.models.compensation import (
    Compensation,
    CompensationFile,
    CompensationApproval,
    CompensationAudit,
    CompensationStatus,
    CompensationCategory,
    ApprovalStatus,
)
from app.models.report import WeeklyReport, WeeklyReportLine, WeeklyReportEntry, ReportStatus
from app.models.salary import Salary, Settings
from app.models.task import Task, TimeLog, TaskStatus, TaskPriority

__all__ = [
    # User models
    "User",
    "Role",
    "UserProjectAccess",
    "RoleName",
    "AccessLevel",
    "user_role",
    "AuditLog",
    # Project models
    "Project",
    "ProjectMember",
    # Compensation models
    "Compensation",
    "CompensationFile",
    "CompensationApproval",
    "CompensationAudit",
    "CompensationStatus",
    "CompensationCategory",
    "ApprovalStatus",
    # Report models
    "WeeklyReport",
    "WeeklyReportLine",
    "WeeklyReportEntry",
    "ReportStatus",
    # Salary models
    "Salary",
    "Settings",
    # Task models
    "Task",
    "TimeLog",
    "TaskStatus",
    "TaskPriority",
]
