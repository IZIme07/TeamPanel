"""
Compensation Service for TeamPanel.
Handles business logic for compensation requests and 3-step approval chain.
"""
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, or_, func
from sqlalchemy.orm import Session, joinedload

from app.models.compensation import (
    Compensation,
    CompensationApproval,
    CompensationAudit,
    CompensationStatus,
    CompensationCategory,
    ApprovalStatus,
)
from app.models.user import User, RoleName
from app.models.project import Project
from app.schemas.compensation import (
    CompensationCreate,
    CompensationUpdate,
    CompensationListParams,
)
from app.services.rbac import RBACService

if TYPE_CHECKING:
    from sqlalchemy.sql import Select


class CompensationValidationError(Exception):
    """Exception raised for compensation validation errors."""
    pass


class CompensationApprovalError(Exception):
    """Exception raised for approval process errors."""
    pass


class CompensationService:
    """
    Service for handling compensation operations.

    Implements:
    - 3-step approval chain (Admin1 → Admin2 → Admin3)
    - One admin cannot approve multiple steps
    - Editing only allowed before first approval
    - Automatic status transitions
    - Comprehensive audit logging
    """

    # Approval status display mapping
    APPROVAL_STATUS_MAP = {
        CompensationStatus.DRAFT: "Draft (not submitted)",
        CompensationStatus.PENDING: "Pending approval (0/3)",
        CompensationStatus.APPROVED_STEP1: "1/3 ✅, 2/3 ⏳, 3/3 ⏳",
        CompensationStatus.APPROVED_STEP2: "1/3 ✅, 2/3 ✅, 3/3 ⏳",
        CompensationStatus.APPROVED: "1/3 ✅, 2/3 ✅, 3/3 ✅",
        CompensationStatus.REJECTED: "Rejected ❌",
        CompensationStatus.CANCELLED: "Cancelled",
        CompensationStatus.PAID: "Paid 💰",
    }

    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user
        self.rbac = RBACService(db, user)

    def _get_approval_status_display(self, compensation: Compensation) -> str:
        """Get human-readable approval status display."""
        # Check if paid
        if compensation.status == CompensationStatus.PAID:
            return self.APPROVAL_STATUS_MAP[CompensationStatus.PAID]

        # Check if rejected
        if compensation.status == CompensationStatus.REJECTED:
            # Find which step was rejected
            rejected_step = self.db.query(CompensationApproval).filter(
                CompensationApproval.compensation_id == compensation.id,
                CompensationApproval.status == ApprovalStatus.REJECTED
            ).first()
            if rejected_step:
                return f"Rejected at step {rejected_step.step_number}/3 ❌"
            return self.APPROVAL_STATUS_MAP[CompensationStatus.REJECTED]

        # Check if cancelled
        if compensation.status == CompensationStatus.CANCELLED:
            return self.APPROVAL_STATUS_MAP[CompensationStatus.CANCELLED]

        # Check if draft
        if compensation.status == CompensationStatus.DRAFT:
            return self.APPROVAL_STATUS_MAP[CompensationStatus.DRAFT]

        # Build status from approval steps
        approvals = {a.step_number: a for a in compensation.approvals}
        status_parts = []

        for step in range(1, 4):
            approval = approvals.get(step)
            if not approval:
                status_parts.append(f"{step}/3 ⏳")
            elif approval.status == ApprovalStatus.APPROVED:
                status_parts.append(f"{step}/3 ✅")
            elif approval.status == ApprovalStatus.REJECTED:
                status_parts.append(f"{step}/3 ❌")
            else:
                status_parts.append(f"{step}/3 ⏳")

        return ", ".join(status_parts)

    def _get_current_step(self, compensation: Compensation) -> int:
        """Get current approval step (1-3)."""
        if compensation.status == CompensationStatus.DRAFT:
            return 0
        if compensation.status == CompensationStatus.APPROVED:
            return 3
        if compensation.status in [CompensationStatus.REJECTED, CompensationStatus.CANCELLED]:
            return 0

        # Find the first pending or unapproved step
        for step in range(1, 4):
            approval = next((a for a in compensation.approvals if a.step_number == step), None)
            if not approval or approval.status == ApprovalStatus.PENDING:
                return step

        return 3

    def _create_audit_log(
        self,
        compensation_id: int,
        action: str,
        payload: Optional[Dict[str, Any]] = None
    ) -> None:
        """Create an audit log entry."""
        audit_entry = CompensationAudit(
            compensation_id=compensation_id,
            actor_id=self.user.id,
            action=action,
            payload_json=payload,
            created_at=datetime.utcnow()
        )
        self.db.add(audit_entry)
        self.db.commit()

    def _initialize_approval_steps(self, compensation: Compensation) -> None:
        """Initialize the 3 approval steps for a compensation."""
        for step in range(1, 4):
            approval = CompensationApproval(
                compensation_id=compensation.id,
                step_number=step,
                status=ApprovalStatus.PENDING,
                created_at=datetime.utcnow()
            )
            self.db.add(approval)
        self.db.commit()

    def _check_can_edit(self, compensation: Compensation) -> Tuple[bool, str]:
        """Check if compensation can be edited."""
        if compensation.status == CompensationStatus.DRAFT:
            return True, "Can edit (draft)"

        # Check if any approval has been made
        first_approval = self.db.query(CompensationApproval).filter(
            CompensationApproval.compensation_id == compensation.id,
            CompensationApproval.step_number == 1
        ).first()

        if first_approval and first_approval.status != ApprovalStatus.PENDING:
            return False, "Cannot edit after first approval"

        # Allow editing if still pending and no approvals yet
        if compensation.status == CompensationStatus.PENDING:
            return True, "Can edit (no approvals yet)"

        return False, f"Cannot edit compensation in status: {compensation.status.value}"

    def _check_can_approve(self, compensation: Compensation, step: int) -> Tuple[bool, str]:
        """
        Check if current user can approve the specified step.

        Rules:
        - Must be Admin, Finance, or SuperAdmin
        - Cannot approve own compensation
        - Different admins must approve each step
        - Can only approve the current pending step
        """
        # Check if user can approve compensations
        if not self.rbac.can_approve_compensation(compensation.id):
            return False, "No permission to approve this compensation"

        # Cannot approve own compensation
        if compensation.user_id == self.user.id:
            return False, "Cannot approve own compensation"

        # Check if this step is already approved/rejected
        approval = next((a for a in compensation.approvals if a.step_number == step), None)
        if not approval:
            return False, f"Step {step} does not exist"

        if approval.status != ApprovalStatus.PENDING:
            return False, f"Step {step} already {approval.status.value}"

        # Check if this is the correct step to approve (must be sequential)
        current_step = self._get_current_step(compensation)
        if step != current_step:
            return False, f"Must approve step {current_step} first (current step is {current_step}, requested {step})"

        # Check that different admins approve each step
        if approval.approver_user_id and approval.approver_user_id == self.user.id:
            return False, "You already approved this step"

        # Check if user already approved a previous step
        previous_approvals = [a for a in compensation.approvals if a.approver_user_id == self.user.id and a.status == ApprovalStatus.APPROVED]
        if previous_approvals:
            return False, f"You already approved step {previous_approvals[0].step_number}. Different admins must approve each step."

        return True, "Can approve"

    def validate_compensation(self, data: CompensationCreate) -> Tuple[bool, str]:
        """
        Validate compensation data before creation.

        Checks:
        - Amount > 0
        - Date not in the future
        - Project exists and is accessible
        - Valid category
        """
        # Check amount is positive
        if data.amount <= 0:
            return False, "Amount must be positive"

        # Check date is not in the future
        if data.expense_date > datetime.utcnow():
            return False, "Expense date cannot be in the future"

        # Check project exists and is accessible
        project = self.db.query(Project).filter(Project.id == data.project_id).first()
        if not project:
            return False, f"Project {data.project_id} not found"

        if not project.is_active:
            return False, f"Project '{project.name}' is not active"

        # Check user has access to project
        if not self.rbac.can_access_project(data.project_id):
            return False, "No access to this project"

        # Check currency
        if not data.currency or len(data.currency) != 3:
            return False, "Currency must be a 3-letter code"

        return True, "Validation passed"

    def create_compensation(self, data: CompensationCreate) -> Compensation:
        """
        Create a new compensation request.

        Args:
            data: CompensationCreate schema with compensation details

        Returns:
            Created Compensation object

        Raises:
            CompensationValidationError: If validation fails
        """
        # Validate
        is_valid, message = self.validate_compensation(data)
        if not is_valid:
            raise CompensationValidationError(message)

        # Create compensation
        compensation = Compensation(
            user_id=self.user.id,
            project_id=data.project_id,
            category_id=data.category,
            amount=data.amount,
            currency=data.currency.upper(),
            expense_date=data.expense_date,
            description=data.description,
            status=CompensationStatus.DRAFT if not data.submit else CompensationStatus.PENDING,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        self.db.add(compensation)
        self.db.commit()
        self.db.refresh(compensation)

        # Initialize approval steps if submitted
        if data.submit:
            self._initialize_approval_steps(compensation)
            self._create_audit_log(
                compensation.id,
                "compensation.submit",
                {"action": "submit_for_approval"}
            )
        else:
            self._create_audit_log(
                compensation.id,
                "compensation.create",
                {"action": "create_draft", **data.model_dump(mode='json')}
            )

        return compensation

    def update_compensation(self, compensation_id: int, data: CompensationUpdate) -> Compensation:
        """
        Update a compensation request.

        Only allowed before first approval.

        Args:
            compensation_id: ID of compensation to update
            data: CompensationUpdate schema with changes

        Returns:
            Updated Compensation object

        Raises:
            CompensationApprovalError: If editing is not allowed
            CompensationValidationError: If validation fails
        """
        compensation = self.db.query(Compensation).filter(Compensation.id == compensation_id).first()
        if not compensation:
            raise CompensationApprovalError("Compensation not found")

        # Check ownership
        if compensation.user_id != self.user.id and not self.rbac.has_role(RoleName.SUPER_ADMIN):
            raise CompensationApprovalError("Only the owner can edit the compensation")

        # Check if can edit
        can_edit, message = self._check_can_edit(compensation)
        if not can_edit:
            raise CompensationApprovalError(message)

        # Apply updates
        update_data = data.model_dump(exclude_unset=True)
        changes = {}

        if 'project_id' in update_data and update_data['project_id'] is not None:
            # Validate new project
            project = self.db.query(Project).filter(Project.id == update_data['project_id']).first()
            if not project or not project.is_active:
                raise CompensationValidationError("Invalid project")
            if not self.rbac.can_access_project(update_data['project_id']):
                raise CompensationValidationError("No access to new project")
            changes['project_id'] = {'old': compensation.project_id, 'new': update_data['project_id']}
            compensation.project_id = update_data['project_id']

        if 'category' in update_data and update_data['category'] is not None:
            changes['category'] = {'old': compensation.category_id.value, 'new': update_data['category'].value}
            compensation.category_id = update_data['category']

        if 'amount' in update_data and update_data['amount'] is not None:
            if update_data['amount'] <= 0:
                raise CompensationValidationError("Amount must be positive")
            changes['amount'] = {'old': str(compensation.amount), 'new': str(update_data['amount'])}
            compensation.amount = update_data['amount']

        if 'currency' in update_data and update_data['currency'] is not None:
            changes['currency'] = {'old': compensation.currency, 'new': update_data['currency'].upper()}
            compensation.currency = update_data['currency'].upper()

        if 'expense_date' in update_data and update_data['expense_date'] is not None:
            if update_data['expense_date'] > datetime.utcnow():
                raise CompensationValidationError("Expense date cannot be in the future")
            changes['expense_date'] = {'old': compensation.expense_date.isoformat(), 'new': update_data['expense_date'].isoformat()}
            compensation.expense_date = update_data['expense_date']

        if 'description' in update_data and update_data['description'] is not None:
            changes['description'] = {'old': compensation.description, 'new': update_data['description']}
            compensation.description = update_data['description']

        if 'comment' in update_data:
            changes['comment'] = {'old': compensation.comment, 'new': update_data['comment']}
            compensation.comment = update_data['comment']

        compensation.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(compensation)

        # Audit log
        self._create_audit_log(
            compensation.id,
            "compensation.update",
            {"action": "update", "changes": changes}
        )

        return compensation

    def submit_compensation(self, compensation_id: int) -> Compensation:
        """
        Submit a draft compensation for approval.

        Args:
            compensation_id: ID of compensation to submit

        Returns:
            Updated Compensation object

        Raises:
            CompensationApprovalError: If submission is not allowed
        """
        compensation = self.db.query(Compensation).filter(Compensation.id == compensation_id).first()
        if not compensation:
            raise CompensationApprovalError("Compensation not found")

        # Check ownership
        if compensation.user_id != self.user.id:
            raise CompensationApprovalError("Only the owner can submit the compensation")

        # Check status
        if compensation.status != CompensationStatus.DRAFT:
            raise CompensationApprovalError(f"Cannot submit compensation in status: {compensation.status.value}")

        # Update status
        compensation.status = CompensationStatus.PENDING
        compensation.updated_at = datetime.utcnow()
        self.db.commit()

        # Initialize approval steps
        self._initialize_approval_steps(compensation)

        # Audit log
        self._create_audit_log(
            compensation.id,
            "compensation.submit",
            {"action": "submit_for_approval"}
        )

        return compensation

    def cancel_compensation(self, compensation_id: int) -> Compensation:
        """
        Cancel a compensation request.

        Only owner can cancel, and only if not already approved/paid.

        Args:
            compensation_id: ID of compensation to cancel

        Returns:
            Updated Compensation object

        Raises:
            CompensationApprovalError: If cancellation is not allowed
        """
        compensation = self.db.query(Compensation).filter(Compensation.id == compensation_id).first()
        if not compensation:
            raise CompensationApprovalError("Compensation not found")

        # Check ownership
        if compensation.user_id != self.user.id and not self.rbac.has_role(RoleName.SUPER_ADMIN):
            raise CompensationApprovalError("Only the owner can cancel the compensation")

        # Check if can cancel
        if compensation.status in [CompensationStatus.APPROVED, CompensationStatus.PAID]:
            raise CompensationApprovalError(f"Cannot cancel compensation in status: {compensation.status.value}")

        if compensation.status == CompensationStatus.CANCELLED:
            raise CompensationApprovalError("Compensation is already cancelled")

        # Update status
        old_status = compensation.status
        compensation.status = CompensationStatus.CANCELLED
        compensation.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(compensation)

        # Audit log
        self._create_audit_log(
            compensation.id,
            "compensation.cancel",
            {"action": "cancel", "old_status": old_status.value}
        )

        return compensation

    def approve_compensation(self, compensation_id: int, step: int, comment: Optional[str] = None) -> Compensation:
        """
        Approve a compensation step.

        Args:
            compensation_id: ID of compensation to approve
            step: Step number to approve (1-3)
            comment: Optional approval comment

        Returns:
            Updated Compensation object

        Raises:
            CompensationApprovalError: If approval is not allowed
        """
        compensation = self.db.query(Compensation).options(
            joinedload(Compensation.approvals)
        ).filter(Compensation.id == compensation_id).first()

        if not compensation:
            raise CompensationApprovalError("Compensation not found")

        # Check if can approve
        can_approve, message = self._check_can_approve(compensation, step)
        if not can_approve:
            raise CompensationApprovalError(message)

        # Check status
        if compensation.status in [CompensationStatus.REJECTED, CompensationStatus.CANCELLED, CompensationStatus.PAID]:
            raise CompensationApprovalError(f"Cannot approve compensation in status: {compensation.status.value}")

        # Use transaction to prevent double approval
        try:
            # Lock the approval row
            approval = self.db.query(CompensationApproval).filter(
                CompensationApproval.compensation_id == compensation_id,
                CompensationApproval.step_number == step
            ).with_for_update().first()

            if not approval:
                raise CompensationApprovalError(f"Step {step} not found")

            if approval.status != ApprovalStatus.PENDING:
                raise CompensationApprovalError(f"Step {step} already {approval.status.value}")

            # Update approval
            approval.status = ApprovalStatus.APPROVED
            approval.approver_user_id = self.user.id
            approval.comment = comment
            approval.acted_at = datetime.utcnow()
            self.db.commit()

            # Update compensation status based on approval progress
            self._update_compensation_status(compensation)

            # Audit log
            self._create_audit_log(
                compensation.id,
                "compensation.approve",
                {
                    "action": "approve",
                    "step": step,
                    "comment": comment,
                    "new_status": compensation.status.value
                }
            )

            return compensation

        except Exception as e:
            self.db.rollback()
            raise CompensationApprovalError(f"Approval failed: {str(e)}")

    def reject_compensation(self, compensation_id: int, reason: str) -> Compensation:
        """
        Reject a compensation request.

        Args:
            compensation_id: ID of compensation to reject
            reason: Rejection reason

        Returns:
            Updated Compensation object

        Raises:
            CompensationApprovalError: If rejection is not allowed
        """
        compensation = self.db.query(Compensation).options(
            joinedload(Compensation.approvals)
        ).filter(Compensation.id == compensation_id).first()

        if not compensation:
            raise CompensationApprovalError("Compensation not found")

        # Check if can approve (same permission check)
        if not self.rbac.can_approve_compensation(compensation.id):
            raise CompensationApprovalError("No permission to reject this compensation")

        # Cannot reject own compensation
        if compensation.user_id == self.user.id:
            raise CompensationApprovalError("Cannot reject own compensation")

        # Check status
        if compensation.status in [CompensationStatus.REJECTED, CompensationStatus.CANCELLED, CompensationStatus.PAID, CompensationStatus.DRAFT]:
            raise CompensationApprovalError(f"Cannot reject compensation in status: {compensation.status.value}")

        # Get current step
        current_step = self._get_current_step(compensation)
        if current_step == 0:
            raise CompensationApprovalError("No pending step to reject")

        # Use transaction
        try:
            approval = self.db.query(CompensationApproval).filter(
                CompensationApproval.compensation_id == compensation_id,
                CompensationApproval.step_number == current_step
            ).with_for_update().first()

            if not approval or approval.status != ApprovalStatus.PENDING:
                raise CompensationApprovalError("No pending approval to reject")

            # Update approval
            approval.status = ApprovalStatus.REJECTED
            approval.approver_user_id = self.user.id
            approval.comment = reason
            approval.acted_at = datetime.utcnow()

            # Update compensation status
            compensation.status = CompensationStatus.REJECTED
            compensation.updated_at = datetime.utcnow()

            self.db.commit()
            self.db.refresh(compensation)

            # Audit log
            self._create_audit_log(
                compensation.id,
                "compensation.reject",
                {
                    "action": "reject",
                    "step": current_step,
                    "reason": reason
                }
            )

            return compensation

        except Exception as e:
            self.db.rollback()
            raise CompensationApprovalError(f"Rejection failed: {str(e)}")

    def _update_compensation_status(self, compensation: Compensation) -> None:
        """Update compensation status based on approval progress."""
        approvals = {a.step_number: a for a in compensation.approvals}

        # Check if all 3 steps are approved
        all_approved = all(
            approvals.get(step) and approvals[step].status == ApprovalStatus.APPROVED
            for step in range(1, 4)
        )

        if all_approved:
            compensation.status = CompensationStatus.APPROVED
        elif approvals.get(1) and approvals[1].status == ApprovalStatus.APPROVED:
            if approvals.get(2) and approvals[2].status == ApprovalStatus.APPROVED:
                compensation.status = CompensationStatus.APPROVED_STEP2
            else:
                compensation.status = CompensationStatus.APPROVED_STEP1
        else:
            compensation.status = CompensationStatus.PENDING

        compensation.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(compensation)

    def mark_as_paid(self, compensation_id: int, comment: Optional[str] = None) -> Compensation:
        """
        Mark a compensation as paid (Finance role).

        Args:
            compensation_id: ID of compensation to mark as paid
            comment: Optional payment comment

        Returns:
            Updated Compensation object

        Raises:
            CompensationApprovalError: If marking as paid is not allowed
        """
        compensation = self.db.query(Compensation).filter(Compensation.id == compensation_id).first()
        if not compensation:
            raise CompensationApprovalError("Compensation not found")

        # Check permission (Finance or SuperAdmin only)
        if not self.rbac.can_mark_compensation_paid(compensation_id):
            raise CompensationApprovalError("Only Finance can mark compensation as paid")

        # Check status
        if compensation.status != CompensationStatus.APPROVED:
            raise CompensationApprovalError(f"Can only mark approved compensations as paid (current: {compensation.status.value})")

        if compensation.status == CompensationStatus.PAID:
            raise CompensationApprovalError("Compensation is already marked as paid")

        # Update status
        compensation.status = CompensationStatus.PAID
        compensation.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(compensation)

        # Audit log
        self._create_audit_log(
            compensation.id,
            "compensation.pay",
            {"action": "mark_paid", "comment": comment}
        )

        return compensation

    def get_compensation_list(self, params: CompensationListParams) -> Tuple[List[Compensation], int]:
        """
        Get list of compensations with filters and scope-based filtering.

        Args:
            params: CompensationListParams with filter criteria

        Returns:
            Tuple of (list of compensations, total count)
        """
        # Build base query with scope filtering
        query = self.rbac.filter_compensations_by_scope(
            self.db.query(Compensation).options(
                joinedload(Compensation.user),
                joinedload(Compensation.project),
                joinedload(Compensation.approvals)
            )
        )

        # Apply filters
        if params.project_id is not None:
            query = query.filter(Compensation.project_id == params.project_id)

        if params.employee_id is not None:
            query = query.filter(Compensation.user_id == params.employee_id)

        if params.status is not None:
            query = query.filter(Compensation.status == params.status)

        if params.category is not None:
            query = query.filter(Compensation.category_id == params.category)

        if params.amount_min is not None:
            query = query.filter(Compensation.amount >= params.amount_min)

        if params.amount_max is not None:
            query = query.filter(Compensation.amount <= params.amount_max)

        if params.date_from is not None:
            query = query.filter(Compensation.expense_date >= params.date_from)

        if params.date_to is not None:
            query = query.filter(Compensation.expense_date <= params.date_to)

        if params.period is not None:
            # Parse period (e.g., "2024-01" or "2024-Q1")
            if "-Q" in params.period:
                # Quarter format: 2024-Q1
                year, quarter = params.period.split("-Q")
                year = int(year)
                quarter = int(quarter)
                month_start = (quarter - 1) * 3 + 1
                month_end = quarter * 3
                query = query.filter(
                    and_(
                        func.strftime('%Y', Compensation.expense_date) == str(year),
                        func.strftime('%m', Compensation.expense_date) >= f"{month_start:02d}",
                        func.strftime('%m', Compensation.expense_date) <= f"{month_end:02d}"
                    )
                )
            else:
                # Month format: 2024-01
                query = query.filter(
                    func.strftime('%Y-%m', Compensation.expense_date) == params.period
                )

        # Get total count
        total = query.count()

        # Apply pagination
        compensations = query.offset(params.skip).limit(params.limit).all()

        return compensations, total

    def get_compensation_details(self, compensation_id: int) -> Optional[Compensation]:
        """
        Get compensation details with audit log.

        Args:
            compensation_id: ID of compensation

        Returns:
            Compensation object with relationships loaded, or None
        """
        compensation = self.db.query(Compensation).options(
            joinedload(Compensation.user),
            joinedload(Compensation.project),
            joinedload(Compensation.approvals).joinedload(CompensationApproval.approver),
            joinedload(Compensation.audit_logs).joinedload(CompensationAudit.actor)
        ).filter(Compensation.id == compensation_id).first()

        return compensation

    def get_compensation_audit_log(self, compensation_id: int) -> List[CompensationAudit]:
        """
        Get audit log for a compensation.

        Args:
            compensation_id: ID of compensation

        Returns:
            List of audit log entries
        """
        return self.db.query(CompensationAudit).options(
            joinedload(CompensationAudit.actor)
        ).filter(
            CompensationAudit.compensation_id == compensation_id
        ).order_by(CompensationAudit.created_at.desc()).all()

    def get_next_approver_info(self, compensation: Compensation) -> Optional[Dict[str, Any]]:
        """
        Get information about who can approve the next step.

        Args:
            compensation: Compensation object

        Returns:
            Dict with next approver info, or None if no more approvals needed
        """
        current_step = self._get_current_step(compensation)
        if current_step == 0 or compensation.status == CompensationStatus.APPROVED:
            return None

        return {
            "step": current_step,
            "required_role": "Admin/Finance/SuperAdmin",
            "note": "Different admin must approve each step"
        }
