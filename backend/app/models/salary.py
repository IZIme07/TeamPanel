"""
Salary models for TeamPanel.
Handles user salary information and system settings (Finance module).
"""
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class Salary(Base):
    """Salary model for user compensation tracking (Finance only)."""
    __tablename__ = "salaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    salary_month: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )
    effective_from: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True
    )
    effective_to: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        index=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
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
    user: Mapped["User"] = relationship("User", back_populates="salaries")

    __table_args__ = (
        Index("ix_salaries_user_month", "user_id", "salary_month", unique=True),
        Index("ix_salaries_effective_period", "effective_from", "effective_to"),
    )

    def __repr__(self) -> str:
        return f"<Salary(id={self.id}, user_id={self.user_id}, month={self.salary_month}, amount={self.amount})>"


class Settings(Base):
    """System settings for time tracking and calculations."""
    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Rate mode: "hourly" or "daily"
    rate_mode: Mapped[str] = mapped_column(
        String(20),
        default="hourly",
        nullable=False
    )
    
    # Standard hours per working day
    hours_per_day: Mapped[int] = mapped_column(
        Integer,
        default=8,
        nullable=False
    )
    
    # Maximum hours per day limit
    day_limit: Mapped[int] = mapped_column(
        Integer,
        default=12,
        nullable=False
    )
    
    # Maximum hours per week limit
    week_limit: Mapped[int] = mapped_column(
        Integer,
        default=48,
        nullable=False
    )
    
    # Default currency for the system
    default_currency: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        nullable=False
    )
    
    # Whether overtime is allowed
    overtime_allowed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    
    # Overtime multiplier (e.g., 1.5 for time-and-a-half)
    overtime_multiplier: Mapped[Decimal] = mapped_column(
        Numeric(3, 2),
        default=1.5,
        nullable=False
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    __table_args__ = (
        Index("ix_settings_rate_mode", "rate_mode"),
    )

    def __repr__(self) -> str:
        return f"<Settings(id={self.id}, rate_mode={self.rate_mode}, hours_per_day={self.hours_per_day})>"
