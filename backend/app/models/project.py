"""
Project models for TeamPanel.
"""
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User, UserProjectAccess
    from app.models.compensation import Compensation
    from app.models.report import WeeklyReportLine
    from app.models.task import Task, TimeLog


class Project(Base):
    """Project model representing work projects."""
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    # Relationships
    members: Mapped[List["ProjectMember"]] = relationship(
        "ProjectMember",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    access_rules: Mapped[List["UserProjectAccess"]] = relationship(
        "UserProjectAccess",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    compensations: Mapped[List["Compensation"]] = relationship(
        "Compensation",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    report_lines: Mapped[List["WeeklyReportLine"]] = relationship(
        "WeeklyReportLine",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    tasks: Mapped[List["Task"]] = relationship(
        "Task",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    time_logs: Mapped[List["TimeLog"]] = relationship(
        "TimeLog",
        back_populates="project",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_projects_code_active", "code", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Project(id={self.id}, code={self.code}, name={self.name})>"


class ProjectMember(Base):
    """Project member mapping with role in project."""
    __tablename__ = "project_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    role_in_project: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="member"
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="members")
    user: Mapped["User"] = relationship("User", back_populates="project_memberships")

    __table_args__ = (
        Index("ix_project_members_project_user", "project_id", "user_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<ProjectMember(project_id={self.project_id}, user_id={self.user_id}, role={self.role_in_project})>"
