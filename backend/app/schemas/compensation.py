"""
Compensation schemas for TeamPanel.
Contains Pydantic models for compensation requests and approvals.
"""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator

from app.models.compensation import CompensationStatus, CompensationCategory, ApprovalStatus


class CompensationCreate(BaseModel):
    """Schema for creating a new compensation request."""
    project_id: int = Field(..., gt=0, description="Project ID")
    category: CompensationCategory = Field(..., description="Expense category")
    amount: Decimal = Field(..., gt=0, decimal_places=2, description="Expense amount (must be positive)")
    currency: str = Field(default="USD", max_length=3, description="Currency code (e.g., USD, EUR)")
    expense_date: datetime = Field(..., description="Date when expense was incurred")
    description: str = Field(..., min_length=1, max_length=500, description="Expense description")
    comment: Optional[str] = Field(default=None, max_length=1000, description="Additional comment")
    submit: bool = Field(default=False, description="If True, submit for approval immediately")

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Validate currency is a valid 3-letter code."""
        if not v or len(v) != 3:
            raise ValueError('Currency must be a 3-letter code')
        return v.upper()


class CompensationUpdate(BaseModel):
    """Schema for updating a compensation request."""
    project_id: Optional[int] = Field(default=None, gt=0, description="Project ID")
    category: Optional[CompensationCategory] = Field(default=None, description="Expense category")
    amount: Optional[Decimal] = Field(default=None, gt=0, decimal_places=2, description="Expense amount")
    currency: Optional[str] = Field(default=None, max_length=3, description="Currency code")
    expense_date: Optional[datetime] = Field(default=None, description="Expense date")
    description: Optional[str] = Field(default=None, min_length=1, max_length=500, description="Description")
    comment: Optional[str] = Field(default=None, max_length=1000, description="Additional comment")


class ApprovalStepResponse(BaseModel):
    """Schema for a single approval step."""
    step_number: int = Field(..., description="Step number (1-3)")
    approver_user_id: Optional[int] = Field(default=None, description="Approver user ID")
    approver_name: Optional[str] = Field(default=None, description="Approver name")
    status: ApprovalStatus = Field(..., description="Approval status")
    comment: Optional[str] = Field(default=None, description="Approval comment")
    acted_at: Optional[datetime] = Field(default=None, description="When action was taken")

    model_config = ConfigDict(from_attributes=True)


class CompensationResponse(BaseModel):
    """Schema for compensation response with approval status."""
    id: int = Field(..., description="Compensation ID")
    user_id: int = Field(..., description="Requester user ID")
    user_name: Optional[str] = Field(default=None, description="Requester name")
    project_id: int = Field(..., description="Project ID")
    project_name: Optional[str] = Field(default=None, description="Project name")
    category: CompensationCategory = Field(..., description="Expense category")
    amount: Decimal = Field(..., description="Expense amount")
    currency: str = Field(..., description="Currency code")
    expense_date: datetime = Field(..., description="Expense date")
    description: str = Field(..., description="Expense description")
    comment: Optional[str] = Field(default=None, description="Additional comment")
    status: CompensationStatus = Field(..., description="Current status")
    approval_status_display: str = Field(..., description="Human-readable approval status (e.g., '1/3 ❌, 2/3 ❌, 3/3 ✅')")
    current_step: int = Field(..., description="Current approval step (1-3)")
    approvals: List[ApprovalStepResponse] = Field(default_factory=list, description="Approval steps")
    created_at: datetime = Field(..., description="Created at")
    updated_at: datetime = Field(..., description="Updated at")

    model_config = ConfigDict(from_attributes=True)


class CompensationApprovalAction(str, Enum):
    """Action for approval/rejection."""
    APPROVE = "approve"
    REJECT = "reject"


class CompensationApproveRequest(BaseModel):
    """Schema for approving a compensation step."""
    action: CompensationApprovalAction = Field(default=CompensationApprovalAction.APPROVE, description="Action to take")
    comment: Optional[str] = Field(default=None, max_length=1000, description="Approval/rejection comment")


class CompensationRejectRequest(BaseModel):
    """Schema for rejecting a compensation request."""
    reason: str = Field(..., min_length=1, max_length=1000, description="Rejection reason")


class CompensationMarkPaidRequest(BaseModel):
    """Schema for marking compensation as paid."""
    comment: Optional[str] = Field(default=None, max_length=1000, description="Payment comment")


class CompensationListParams(BaseModel):
    """Schema for compensation list query parameters."""
    period: Optional[str] = Field(default=None, description="Period filter (e.g., '2024-01', '2024-Q1')")
    project_id: Optional[int] = Field(default=None, gt=0, description="Filter by project ID")
    employee_id: Optional[int] = Field(default=None, gt=0, description="Filter by employee/user ID")
    status: Optional[CompensationStatus] = Field(default=None, description="Filter by status")
    category: Optional[CompensationCategory] = Field(default=None, description="Filter by category")
    amount_min: Optional[Decimal] = Field(default=None, ge=0, description="Minimum amount")
    amount_max: Optional[Decimal] = Field(default=None, ge=0, description="Maximum amount")
    date_from: Optional[datetime] = Field(default=None, description="Filter expenses from date")
    date_to: Optional[datetime] = Field(default=None, description="Filter expenses to date")
    skip: int = Field(default=0, ge=0, description="Number of records to skip")
    limit: int = Field(default=100, ge=1, le=500, description="Maximum number of records")


class CompensationAuditEntry(BaseModel):
    """Schema for a single audit log entry."""
    id: int = Field(..., description="Audit entry ID")
    actor_id: Optional[int] = Field(default=None, description="Actor user ID")
    actor_name: Optional[str] = Field(default=None, description="Actor name")
    action: str = Field(..., description="Action performed")
    payload: Optional[Dict[str, Any]] = Field(default=None, description="Action payload")
    created_at: datetime = Field(..., description="When action was performed")

    model_config = ConfigDict(from_attributes=True)


class CompensationAuditResponse(BaseModel):
    """Schema for compensation audit log response."""
    compensation_id: int = Field(..., description="Compensation ID")
    entries: List[CompensationAuditEntry] = Field(default_factory=list, description="Audit entries")


class CompensationListItem(BaseModel):
    """Schema for compensation list item (summary)."""
    id: int = Field(..., description="Compensation ID")
    user_id: int = Field(..., description="Requester user ID")
    user_name: Optional[str] = Field(default=None, description="Requester name")
    project_id: int = Field(..., description="Project ID")
    project_name: Optional[str] = Field(default=None, description="Project name")
    category: CompensationCategory = Field(..., description="Expense category")
    amount: Decimal = Field(..., description="Expense amount")
    currency: str = Field(..., description="Currency code")
    expense_date: datetime = Field(..., description="Expense date")
    status: CompensationStatus = Field(..., description="Current status")
    approval_status_display: str = Field(..., description="Human-readable approval status")
    current_step: int = Field(..., description="Current approval step")
    created_at: datetime = Field(..., description="Created at")

    model_config = ConfigDict(from_attributes=True)


class CompensationListResponse(BaseModel):
    """Schema for compensation list response."""
    items: List[CompensationListItem] = Field(default_factory=list, description="Compensation items")
    total: int = Field(..., description="Total number of items")
    skip: int = Field(..., description="Number of items skipped")
    limit: int = Field(..., description="Maximum items per page")


class CompensationDraftResponse(BaseModel):
    """Schema for compensation draft response."""
    id: int = Field(..., description="Compensation ID")
    message: str = Field(..., description="Status message")
    can_edit: bool = Field(default=True, description="Whether the draft can still be edited")
    can_submit: bool = Field(default=True, description="Whether the draft can be submitted")
