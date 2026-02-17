"""
User and Role models for TeamPanel.
"""
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, List, Optional, Dict, Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Table, Column, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.project import Project, ProjectMember
    from app.models.compensation import Compensation, CompensationApproval
    from app.models.report import WeeklyReport
    from app.models.salary import Salary
    from app.models.task import Task, TimeLog


class RoleName(str, Enum):
    """Available role names in the system."""
    EMPLOYEE = "Employee"
    ADMIN = "Admin"
    FINANCE = "Finance"
    PM = "PM"
    SUPER_ADMIN = "SuperAdmin"


class AccessLevel(str, Enum):
    """Access levels for project access."""
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


# Association table for User <-> Role many-to-many relationship
user_role = Table(
    "user_role",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, nullable=False),
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True, nullable=False),
    Index("ix_user_role_user_id", "user_id"),
    Index("ix_user_role_role_id", "role_id"),
)


class User(Base):
    """User model representing system users."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    team_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    roles: Mapped[List["Role"]] = relationship(
        "Role",
        secondary=user_role,
        back_populates="users",
        lazy="selectin"
    )
    team: Mapped[Optional["User"]] = relationship(
        "User",
        remote_side=[id],
        back_populates="team_members"
    )
    team_members: Mapped[List["User"]] = relationship(
        "User",
        back_populates="team",
        foreign_keys=[team_id]
    )
    project_access: Mapped[List["UserProjectAccess"]] = relationship(
        "UserProjectAccess",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    project_memberships: Mapped[List["ProjectMember"]] = relationship(
        "ProjectMember",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    compensations: Mapped[List["Compensation"]] = relationship(
        "Compensation",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    compensation_approvals: Mapped[List["CompensationApproval"]] = relationship(
        "CompensationApproval",
        back_populates="approver",
        cascade="all, delete-orphan"
    )
    weekly_reports: Mapped[List["WeeklyReport"]] = relationship(
        "WeeklyReport",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    salaries: Mapped[List["Salary"]] = relationship(
        "Salary",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    assigned_tasks: Mapped[List["Task"]] = relationship(
        "Task",
        back_populates="assignee",
        foreign_keys="Task.assignee_id"
    )
    time_logs: Mapped[List["TimeLog"]] = relationship(
        "TimeLog",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(
        "AuditLog",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_users_team_id", "team_id"),
        Index("ix_users_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, name={self.name})>"


class Role(Base):
    """Role model for user permissions."""
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[RoleName] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True
    )

    # Relationships
    users: Mapped[List["User"]] = relationship(
        "User",
        secondary=user_role,
        back_populates="roles"
    )

    def __repr__(self) -> str:
        return f"<Role(id={self.id}, name={self.name})>"


class UserProjectAccess(Base):
    """User project access level mapping."""
    __tablename__ = "user_project_access"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    project_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    access_level: Mapped[AccessLevel] = mapped_column(
        String(20),
        nullable=False,
        default=AccessLevel.READ
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="project_access")
    project: Mapped["Project"] = relationship("Project", back_populates="access_rules")

    __table_args__ = (
        Index("ix_user_project_access_user_project", "user_id", "project_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<UserProjectAccess(user_id={self.user_id}, project_id={self.project_id}, level={self.access_level})>"


class AuditLog(Base):
    """
    Audit log model for tracking all important actions in the system.
    
    Used for:
    - Security auditing
    - Compliance
    - Debugging
    - Activity tracking
    """
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Action performed (e.g., 'auth.login', 'compensation.create')"
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    resource_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Type of resource affected (e.g., 'compensation', 'task')"
    )
    resource_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        index=True,
        comment="ID of the resource affected"
    )
    payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="Additional data about the action"
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45),
        nullable=True,
        comment="IP address of the request (supports IPv6)"
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="User agent string"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("ix_audit_logs_action_created", "action", "created_at"),
        Index("ix_audit_logs_resource_created", "resource_type", "resource_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action={self.action}, user_id={self.user_id}, resource={self.resource_type}:{self.resource_id})>"
