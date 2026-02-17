"""
Weekly Report models for TeamPanel.
Handles weekly time report submission and tracking.
"""
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.project import Project


class ReportStatus(str, Enum):
    """Status of a weekly report."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    RETURNED = "returned"


class WeeklyReport(Base):
    """Weekly report model for time tracking submissions."""
    __tablename__ = "weekly_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    week_start_date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True
    )
    status: Mapped[ReportStatus] = mapped_column(
        SQLEnum(ReportStatus),
        default=ReportStatus.DRAFT,
        nullable=False,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="weekly_reports")
    lines: Mapped[List["WeeklyReportLine"]] = relationship(
        "WeeklyReportLine",
        back_populates="report",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_weekly_reports_user_week", "user_id", "week_start_date", unique=True),
    )

    def __repr__(self) -> str:
        return f"<WeeklyReport(id={self.id}, user_id={self.user_id}, week={self.week_start_date}, status={self.status})>"


class WeeklyReportLine(Base):
    """Report line linking weekly report to a project."""
    __tablename__ = "weekly_report_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("weekly_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    project_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Relationships
    report: Mapped["WeeklyReport"] = relationship("WeeklyReport", back_populates="lines")
    project: Mapped["Project"] = relationship("Project", back_populates="report_lines")
    entries: Mapped[List["WeeklyReportEntry"]] = relationship(
        "WeeklyReportEntry",
        back_populates="line",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_weekly_report_lines_report_project", "report_id", "project_id", unique=True),
    )

    def __repr__(self) -> str:
        return f"<WeeklyReportLine(id={self.id}, report_id={self.report_id}, project_id={self.project_id})>"


class WeeklyReportEntry(Base):
    """Daily time entry within a report line."""
    __tablename__ = "weekly_report_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    line_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("weekly_report_lines.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True
    )
    hours_int: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Hours worked (integer)"
    )

    # Relationships
    line: Mapped["WeeklyReportLine"] = relationship("WeeklyReportLine", back_populates="entries")

    __table_args__ = (
        Index("ix_weekly_report_entries_line_date", "line_id", "date", unique=True),
    )

    def __repr__(self) -> str:
        return f"<WeeklyReportEntry(id={self.id}, line_id={self.line_id}, date={self.date}, hours={self.hours_int})>"
