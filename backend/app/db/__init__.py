"""
Database package.

This module provides database session and Base class.
To register all models with Base, import app.models or call init_models().
"""
from app.db.base import Base
from app.db.session import get_db, engine, SessionLocal, init_db, drop_db


def init_models():
    """
    Initialize all models by importing them.
    This registers all models with Base metadata.
    Call this before using Base.metadata for migrations or table creation.
    """
    # Import all models to register them with Base metadata
    from app.models.user import User, Role, UserProjectAccess, user_role
    from app.models.project import Project, ProjectMember
    from app.models.compensation import (
        Compensation,
        CompensationFile,
        CompensationApproval,
        CompensationAudit,
    )
    from app.models.report import WeeklyReport, WeeklyReportLine, WeeklyReportEntry
    from app.models.salary import Salary, Settings
    from app.models.task import Task, TimeLog


__all__ = [
    "Base",
    "get_db",
    "engine",
    "SessionLocal",
    "init_db",
    "drop_db",
    "init_models",
]
