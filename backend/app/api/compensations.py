"""
Compensation API endpoints for TeamPanel.
Handles compensation requests and 3-step approval chain.
"""
from datetime import datetime
from decimal import Decimal
from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, RoleName
from app.models.compensation import Compensation, CompensationStatus, CompensationCategory, ApprovalStatus
from app.services.compensation import (
    CompensationService,
    CompensationValidationError,
    CompensationApprovalError,
)
from app.schemas.compensation import (
    CompensationCreate,
    CompensationUpdate,
    CompensationResponse,
    CompensationApproveRequest,
    CompensationRejectRequest,
    CompensationMarkPaidRequest,
    CompensationListParams,
    CompensationListResponse,
    CompensationListItem,
    CompensationAuditResponse,
    CompensationAuditEntry,
    CompensationDraftResponse,
)
from app.schemas.rbac import Scope
from app.api.deps import (
    CurrentUser,
    DBSession,
    require_permission,
    require_role,
)


router = APIRouter(prefix="/compensations", tags=["Compensations"])


def get_compensation_service(
    db: DBSession,
    current_user: CurrentUser
) -> CompensationService:
    """Get compensation service instance."""
    return CompensationService(db, current_user)


def _get_current_step(compensation: Compensation) -> int:
    """Get current approval step (1-3), 0 when not applicable."""
    if compensation.status == CompensationStatus.DRAFT:
        return 0
    if compensation.status == CompensationStatus.APPROVED:
        return 3
    if compensation.status in [CompensationStatus.REJECTED, CompensationStatus.CANCELLED]:
        return 0

    for step in range(1, 4):
        approval = next((a for a in compensation.approvals if a.step_number == step), None)
        if not approval or approval.status == ApprovalStatus.PENDING:
            return step

    return 3


def _get_approval_status_display(compensation: Compensation) -> str:
    """Build human-readable approval status from loaded approval steps."""
    if compensation.status == CompensationStatus.PAID:
        return "Paid"
    if compensation.status == CompensationStatus.CANCELLED:
        return "Cancelled"
    if compensation.status == CompensationStatus.DRAFT:
        return "Draft"

    if compensation.status == CompensationStatus.REJECTED:
        rejected_step = next(
            (a for a in compensation.approvals if a.status == ApprovalStatus.REJECTED),
            None,
        )
        if rejected_step:
            return f"Rejected at step {rejected_step.step_number}/3"
        return "Rejected"

    approvals = {a.step_number: a for a in compensation.approvals}
    status_parts = []
    for step in range(1, 4):
        approval = approvals.get(step)
        if not approval or approval.status == ApprovalStatus.PENDING:
            status_parts.append(f"{step}/3 pending")
        elif approval.status == ApprovalStatus.APPROVED:
            status_parts.append(f"{step}/3 approved")
        else:
            status_parts.append(f"{step}/3 rejected")

    return ", ".join(status_parts)


def _build_compensation_response(compensation: Compensation) -> CompensationResponse:
    """Build compensation response with approval status display."""
    approval_status_display = _get_approval_status_display(compensation)
    current_step = _get_current_step(compensation)

    # Build approval steps
    approvals = []
    for approval in sorted(compensation.approvals, key=lambda a: a.step_number):
        approvals.append({
            "step_number": approval.step_number,
            "approver_user_id": approval.approver_user_id,
            "approver_name": approval.approver.name if approval.approver else None,
            "status": approval.status,
            "comment": approval.comment,
            "acted_at": approval.acted_at,
        })

    return CompensationResponse(
        id=compensation.id,
        user_id=compensation.user_id,
        user_name=compensation.user.name if compensation.user else None,
        project_id=compensation.project_id,
        project_name=compensation.project.name if compensation.project else None,
        category=compensation.category_id,
        amount=compensation.amount,
        currency=compensation.currency,
        expense_date=compensation.expense_date,
        description=compensation.description,
        comment=compensation.comment,
        status=compensation.status,
        approval_status_display=approval_status_display,
        current_step=current_step,
        approvals=approvals,
        created_at=compensation.created_at,
        updated_at=compensation.updated_at,
    )


def _build_compensation_list_item(compensation: Compensation) -> CompensationListItem:
    """Build compensation list item."""
    approval_status_display = _get_approval_status_display(compensation)
    current_step = _get_current_step(compensation)

    return CompensationListItem(
        id=compensation.id,
        user_id=compensation.user_id,
        user_name=compensation.user.name if compensation.user else None,
        project_id=compensation.project_id,
        project_name=compensation.project.name if compensation.project else None,
        category=compensation.category_id,
        amount=compensation.amount,
        currency=compensation.currency,
        expense_date=compensation.expense_date,
        status=compensation.status,
        approval_status_display=approval_status_display,
        current_step=current_step,
        created_at=compensation.created_at,
    )


@router.get("", response_model=CompensationListResponse)
async def list_compensations(
    current_user: CurrentUser,
    db: DBSession,
    period: Optional[str] = Query(default=None, description="Period filter (e.g., '2024-01', '2024-Q1')"),
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    employee_id: Optional[int] = Query(default=None, gt=0, description="Filter by employee/user ID"),
    status_filter: Optional[CompensationStatus] = Query(default=None, alias="status", description="Filter by status"),
    category: Optional[CompensationCategory] = Query(default=None, description="Filter by category"),
    amount_min: Optional[Decimal] = Query(default=None, ge=0, description="Minimum amount"),
    amount_max: Optional[Decimal] = Query(default=None, ge=0, description="Maximum amount"),
    date_from: Optional[datetime] = Query(default=None, description="Filter expenses from date"),
    date_to: Optional[datetime] = Query(default=None, description="Filter expenses to date"),
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=100, ge=1, le=500, description="Maximum number of records"),
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    List compensation requests with filters.

    **Query Parameters:**
    - `period`: Filter by period (e.g., '2024-01' for January 2024, '2024-Q1' for Q1 2024)
    - `project_id`: Filter by project ID
    - `employee_id`: Filter by employee/user ID
    - `status`: Filter by status (draft, pending, approved_step1, approved_step2, approved, rejected, cancelled, paid)
    - `category`: Filter by category (transport, meals, accommodation, equipment, software, training, communication, other)
    - `amount_min`: Minimum amount filter
    - `amount_max`: Maximum amount filter
    - `date_from`: Filter expenses from date
    - `date_to`: Filter expenses to date
    - `skip`: Pagination offset
    - `limit`: Maximum records to return (max 500)

    **Scope-based filtering:**
    - Employees see only their own compensations
    - PMs see compensations in their projects
    - Admins/Finance/SuperAdmins see all compensations

    **Permissions:** `compensations:read`
    """
    params = CompensationListParams(
        period=period,
        project_id=project_id,
        employee_id=employee_id,
        status=status_filter,
        category=category,
        amount_min=amount_min,
        amount_max=amount_max,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit,
    )

    compensations, total = compensation_service.get_compensation_list(params)

    items = [_build_compensation_list_item(c) for c in compensations]

    return CompensationListResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=CompensationResponse, status_code=status.HTTP_201_CREATED)
async def create_compensation(
    data: CompensationCreate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Create a new compensation request.

    **Request Body:**
    - `project_id`: Project ID (must be accessible to user)
    - `category`: Expense category (transport, meals, accommodation, equipment, software, training, communication, other)
    - `amount`: Expense amount (must be positive)
    - `currency`: Currency code (3 letters, e.g., USD, EUR) - default: USD
    - `expense_date`: Date when expense was incurred (cannot be in the future)
    - `description`: Expense description (1-500 characters)
    - `comment`: Optional additional comment (max 1000 characters)
    - `submit`: If True, submit for approval immediately; if False, save as draft

    **Validations:**
    - Amount must be positive
    - Expense date cannot be in the future
    - Project must exist and be active
    - User must have access to the project

    **Permissions:** `compensations:write`
    """
    try:
        compensation = compensation_service.create_compensation(data)
    except CompensationValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Reload with relationships
    compensation = compensation_service.get_compensation_details(compensation.id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation created but not found"
        )

    return _build_compensation_response(compensation)


@router.get("/{compensation_id}", response_model=CompensationResponse)
async def get_compensation(
    compensation_id: int,
    current_user: CurrentUser,
    db: DBSession,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Get compensation details by ID.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Response includes:**
    - All compensation details
    - Approval steps with status
    - Human-readable approval status (e.g., "1/3 ✅, 2/3 ⏳, 3/3 ⏳")
    - Current approval step

    **Permissions:** `compensations:read` + access check (owner, project access, or admin)
    """
    compensation = compensation_service.get_compensation_details(compensation_id)

    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    # Check access
    if not compensation_service.rbac.can_access_compensation(compensation_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Not owner or no project access"
        )

    return _build_compensation_response(compensation)


@router.patch("/{compensation_id}", response_model=CompensationResponse)
async def update_compensation(
    compensation_id: int,
    data: CompensationUpdate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Update a compensation request.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Request Body:** (all fields optional)
    - `project_id`: New project ID
    - `category`: New category
    - `amount`: New amount
    - `currency`: New currency code
    - `expense_date`: New expense date
    - `description`: New description
    - `comment`: New comment

    **Restrictions:**
    - Only owner can edit
    - Editing only allowed before first approval
    - Same validations apply as for creation

    **Permissions:** `compensations:write` + ownership check
    """
    try:
        compensation = compensation_service.update_compensation(compensation_id, data)
    except CompensationApprovalError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except CompensationValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Reload with relationships
    compensation = compensation_service.get_compensation_details(compensation.id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    return _build_compensation_response(compensation)


@router.delete("/{compensation_id}", response_model=dict)
async def cancel_compensation(
    compensation_id: int,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Cancel a compensation request.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Restrictions:**
    - Only owner can cancel (or SuperAdmin)
    - Cannot cancel if already approved or paid

    **Permissions:** `compensations:delete` + ownership check
    """
    try:
        compensation = compensation_service.cancel_compensation(compensation_id)
    except CompensationApprovalError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    return {
        "message": "Compensation cancelled successfully",
        "compensation_id": compensation_id,
        "status": compensation.status.value,
    }


@router.post("/{compensation_id}/submit", response_model=CompensationResponse)
async def submit_compensation(
    compensation_id: int,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Submit a draft compensation for approval.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Restrictions:**
    - Only owner can submit
    - Compensation must be in draft status

    **Permissions:** `compensations:write` + ownership check
    """
    try:
        compensation = compensation_service.submit_compensation(compensation_id)
    except CompensationApprovalError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    compensation = compensation_service.get_compensation_details(compensation.id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    return _build_compensation_response(compensation)


@router.post("/{compensation_id}/approve", response_model=CompensationResponse)
async def approve_compensation(
    compensation_id: int,
    data: CompensationApproveRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Approve a compensation step.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Request Body:**
    - `action`: "approve" (default)
    - `comment`: Optional approval comment

    **3-Step Approval Chain:**
    - Step 1: First admin approves
    - Step 2: Different admin approves
    - Step 3: Third admin approves → Status becomes "Approved"

    **Rules:**
    - Different admins must approve each step
    - One admin cannot approve multiple steps
    - Must approve in sequence (1 → 2 → 3)
    - Cannot approve own compensation

    **Permissions:** `compensations:approve` + approval access check
    """
    # Determine which step to approve
    compensation = compensation_service.get_compensation_details(compensation_id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    current_step = compensation_service._get_current_step(compensation)
    if current_step == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending step to approve"
        )

    try:
        compensation = compensation_service.approve_compensation(
            compensation_id,
            current_step,
            data.comment
        )
    except CompensationApprovalError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    compensation = compensation_service.get_compensation_details(compensation.id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    return _build_compensation_response(compensation)


@router.post("/{compensation_id}/reject", response_model=CompensationResponse)
async def reject_compensation(
    compensation_id: int,
    data: CompensationRejectRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Reject a compensation request.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Request Body:**
    - `reason`: Rejection reason (required, 1-1000 characters)

    **Effects:**
    - Status becomes "Rejected"
    - Further approvals are not possible
    - Current step is marked as rejected

    **Permissions:** `compensations:approve` + approval access check
    """
    try:
        compensation = compensation_service.reject_compensation(
            compensation_id,
            data.reason
        )
    except CompensationApprovalError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    compensation = compensation_service.get_compensation_details(compensation.id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    return _build_compensation_response(compensation)


@router.post("/{compensation_id}/mark-paid", response_model=CompensationResponse)
async def mark_compensation_paid(
    compensation_id: int,
    data: CompensationMarkPaidRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Mark a compensation as paid (Finance role only).

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Request Body:**
    - `comment`: Optional payment comment

    **Requirements:**
    - Compensation must be in "Approved" status
    - User must have Finance or SuperAdmin role

    **Permissions:** `compensations:pay` (Finance role)
    """
    try:
        compensation = compensation_service.mark_as_paid(
            compensation_id,
            data.comment
        )
    except CompensationApprovalError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    compensation = compensation_service.get_compensation_details(compensation.id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    return _build_compensation_response(compensation)


@router.get("/{compensation_id}/audit", response_model=CompensationAuditResponse)
async def get_compensation_audit_log(
    compensation_id: int,
    current_user: CurrentUser,
    db: DBSession,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Get audit log for a compensation.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Response includes:**
    - All actions performed on the compensation
    - Actor information
    - Timestamps
    - Action payloads

    **Permissions:** `compensations:read` + access check
    """
    compensation = compensation_service.get_compensation_details(compensation_id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    # Check access
    if not compensation_service.rbac.can_access_compensation(compensation_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    audit_logs = compensation_service.get_compensation_audit_log(compensation_id)

    entries = [
        CompensationAuditEntry(
            id=audit.id,
            actor_id=audit.actor_id,
            actor_name=audit.actor.name if audit.actor else None,
            action=audit.action,
            payload=audit.payload_json,
            created_at=audit.created_at,
        )
        for audit in audit_logs
    ]

    return CompensationAuditResponse(
        compensation_id=compensation_id,
        entries=entries,
    )


@router.post("/{compensation_id}/draft", response_model=CompensationDraftResponse)
async def convert_to_draft(
    compensation_id: int,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    compensation_service: CompensationService = Depends(get_compensation_service),
):
    """
    Convert a pending compensation back to draft.

    **Path Parameters:**
    - `compensation_id`: Compensation ID

    **Restrictions:**
    - Only owner can convert to draft
    - Only allowed if no approvals have been made yet
    - Compensation must be in "pending" status

    **Permissions:** `compensations:write` + ownership check
    """
    compensation = compensation_service.get_compensation_details(compensation_id)
    if not compensation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compensation not found"
        )

    # Check ownership
    if compensation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owner can convert to draft"
        )

    # Check status
    if compensation.status != CompensationStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Can only convert pending compensations to draft (current: {compensation.status.value})"
        )

    # Check if any approvals have been made
    has_approvals = any(a.status != ApprovalStatus.PENDING for a in compensation.approvals)
    if has_approvals:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot convert to draft after approvals have been made"
        )

    # Update status
    compensation.status = CompensationStatus.DRAFT
    compensation.updated_at = datetime.utcnow()
    compensation_service.db.commit()
    compensation_service.db.refresh(compensation)

    # Audit log
    compensation_service._create_audit_log(
        compensation_id,
        "compensation.convert_to_draft",
        {"action": "convert_to_draft"}
    )

    return CompensationDraftResponse(
        id=compensation_id,
        message="Compensation converted to draft",
        can_edit=True,
        can_submit=True,
    )
