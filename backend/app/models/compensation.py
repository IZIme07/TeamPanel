"""
Compensation models for TeamPanel.
Handles expense compensation requests and approvals.
"""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, Numeric, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.project import Project


class CompensationStatus(str, Enum):
    """Status of a compensation request."""
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED_STEP1 = "approved_step1"
    APPROVED_STEP2 = "approved_step2"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    PAID = "paid"


class CompensationCategory(str, Enum):
    """Categories for compensation expenses."""
    TRANSPORT = "transport"
    MEALS = "meals"
    ACCOMMODATION = "accommodation"
    EQUIPMENT = "equipment"
    SOFTWARE = "software"
    TRAINING = "training"
    COMMUNICATION = "communication"
    OTHER = "other"


class ApprovalStatus(str, Enum):
    """Status of an approval action."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Compensation(Base):
    """Compensation request model for expense reimbursements."""
    __tablename__ = "compensations"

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
    category_id: Mapped[CompensationCategory] = mapped_column(
        SQLEnum(CompensationCategory),
        nullable=False,
        index=True
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        nullable=False
    )
    expense_date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    status: Mapped[CompensationStatus] = mapped_column(
        SQLEnum(CompensationStatus),
        default=CompensationStatus.DRAFT,
        nullable=False,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="compensations")
    project: Mapped["Project"] = relationship("Project", back_populates="compensations")
    files: Mapped[List["CompensationFile"]] = relationship(
        "CompensationFile",
        back_populates="compensation",
        cascade="all, delete-orphan"
    )
    approvals: Mapped[List["CompensationApproval"]] = relationship(
        "CompensationApproval",
        back_populates="compensation",
        cascade="all, delete-orphan",
        order_by="CompensationApproval.step_number"
    )
    audit_logs: Mapped[List["CompensationAudit"]] = relationship(
        "CompensationAudit",
        back_populates="compensation",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_compensations_user_status", "user_id", "status"),
        Index("ix_compensations_project_date", "project_id", "expense_date"),
        Index("ix_compensations_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Compensation(id={self.id}, user_id={self.user_id}, amount={self.amount}, status={self.status})>"


class CompensationFile(Base):
    """File attachments for compensation requests."""
    __tablename__ = "compensation_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    compensation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("compensations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    file_url: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )
    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    compensation: Mapped["Compensation"] = relationship("Compensation", back_populates="files")

    __table_args__ = (
        Index("ix_compensation_files_compensation", "compensation_id"),
    )

    def __repr__(self) -> str:
        return f"<CompensationFile(id={self.id}, compensation_id={self.compensation_id}, name={self.file_name})>"


class CompensationApproval(Base):
    """Approval steps for compensation requests (3-step approval process)."""
    __tablename__ = "compensation_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    compensation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("compensations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    step_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Approval step number (1-3)"
    )
    approver_user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    status: Mapped[ApprovalStatus] = mapped_column(
        SQLEnum(ApprovalStatus),
        default=ApprovalStatus.PENDING,
        nullable=False
    )
    comment: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    acted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    compensation: Mapped["Compensation"] = relationship("Compensation", back_populates="approvals")
    approver: Mapped[Optional["User"]] = relationship("User", back_populates="compensation_approvals")

    __table_args__ = (
        Index("ix_compensation_approvals_compensation_step", "compensation_id", "step_number", unique=True),
        Index("ix_compensation_approvals_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<CompensationApproval(id={self.id}, compensation_id={self.compensation_id}, step={self.step_number}, status={self.status})>"


class CompensationAudit(Base):
    """Audit log for compensation request changes."""
    __tablename__ = "compensation_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    compensation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("compensations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    actor_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )
    payload_json: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )

    # Relationships
    compensation: Mapped["Compensation"] = relationship("Compensation", back_populates="audit_logs")

    __table_args__ = (
        Index("ix_compensation_audit_compensation_created", "compensation_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<CompensationAudit(id={self.id}, compensation_id={self.compensation_id}, action={self.action})>"
