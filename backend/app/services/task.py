"""
Task Service for TeamPanel.
Handles business logic for task management and time tracking.
"""
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, or_, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.task import Task, TimeLog, TaskStatus, TaskPriority
from app.models.user import User, RoleName
from app.models.project import Project
from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskListParams,
    TaskAssignRequest,
    TaskStatusChangeRequest,
    TaskAnalyticsParams,
    TimeLogCreate,
    TimeLogListParams,
)
from app.services.rbac import RBACService
from app.services.audit import AuditService, AuditAction

if TYPE_CHECKING:
    from sqlalchemy.sql import Select


class TaskValidationError(Exception):
    """Exception raised for task validation errors."""
    pass


class TaskAccessError(Exception):
    """Exception raised for task access errors."""
    pass


class TimeLogValidationError(Exception):
    """Exception raised for time log validation errors."""
    pass


class TaskService:
    """
    Service for handling task operations.

    Implements:
    - Task CRUD operations
    - Task assignment and status changes
    - Time logging
    - Analytics with estimate vs actual comparison
    - Scope-based filtering
    - Comprehensive audit logging
    """

    # Status display mapping
    STATUS_DISPLAY_MAP = {
        TaskStatus.BACKLOG: "Backlog",
        TaskStatus.TODO: "To Do",
        TaskStatus.IN_PROGRESS: "In Progress",
        TaskStatus.IN_REVIEW: "In Review",
        TaskStatus.DONE: "Done",
        TaskStatus.BLOCKED: "Blocked",
        TaskStatus.CANCELLED: "Cancelled",
    }

    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user
        self.rbac = RBACService(db, user)
        self.audit_service = AuditService(db)

    # ==================== Helper Methods ====================

    def _get_status_display(self, status: TaskStatus) -> str:
        """Get human-readable status display."""
        return self.STATUS_DISPLAY_MAP.get(status, status.value)

    def _create_audit_log(
        self,
        action: str,
        resource_type: str,
        resource_id: int,
        payload: Optional[Dict[str, Any]] = None
    ) -> None:
        """Create an audit log entry."""
        self.audit_service.log(
            action=action,
            user=self.user,
            resource_type=resource_type,
            resource_id=resource_id,
            payload=payload,
        )

    def _calculate_actual_hours(self, task_id: int) -> Decimal:
        """Calculate total actual hours from time logs for a task."""
        result = self.db.query(func.sum(TimeLog.hours)).filter(
            TimeLog.task_id == task_id
        ).first()
        return result[0] or Decimal("0")

    def _check_task_access(self, task_id: int) -> Task:
        """Check if user can access a task and return it."""
        task = self.db.query(Task).options(
            joinedload(Task.project),
            joinedload(Task.assignee),
        ).filter(Task.id == task_id).first()

        if not task:
            raise TaskAccessError("Task not found")

        if not self.rbac.can_access_task(task_id):
            raise TaskAccessError("Access denied: No permission to access this task")

        return task

    def _check_assignee_access(self, assignee_id: Optional[int]) -> None:
        """Check if assignee has access to the project."""
        if assignee_id is None:
            return

        assignee = self.db.query(User).filter(User.id == assignee_id).first()
        if not assignee:
            raise TaskValidationError(f"User {assignee_id} not found")

        if not assignee.is_active:
            raise TaskValidationError(f"User {assignee_id} is not active")

    # ==================== Validation Methods ====================

    def validate_task(self, data: TaskCreate, is_update: bool = False) -> Tuple[bool, List[str], List[str]]:
        """
        Validate task data before creation/update.

        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        errors = []
        warnings = []

        # Check project exists and is accessible
        project = self.db.query(Project).filter(Project.id == data.project_id).first()
        if not project:
            errors.append(f"Project {data.project_id} not found")
        elif not project.is_active:
            errors.append(f"Project '{project.name}' is not active")
        elif not self.rbac.can_access_project(data.project_id):
            errors.append("No access to this project")

        # Check estimate hours
        if data.estimate_hours is not None and data.estimate_hours < 0:
            errors.append("Estimate hours must be >= 0")

        # Check due date
        if data.due_date and data.due_date < datetime.utcnow():
            warnings.append("Due date is in the past")

        # Check assignee
        if data.assignee_id is not None:
            assignee = self.db.query(User).filter(User.id == data.assignee_id).first()
            if not assignee:
                errors.append(f"Assignee user {data.assignee_id} not found")
            elif not assignee.is_active:
                errors.append(f"Assignee user {data.assignee_id} is not active")
            else:
                # Check if assignee has access to the project
                assignee_rbac = RBACService(self.db, assignee)
                if data.project_id not in assignee_rbac.accessible_project_ids:
                    warnings.append(f"Assignee does not have access to project {data.project_id}")

        return len(errors) == 0, errors, warnings

    # ==================== Task CRUD Operations ====================

    def create_task(self, data: TaskCreate) -> Task:
        """
        Create a new task.

        Args:
            data: TaskCreate schema with task details

        Returns:
            Created Task object

        Raises:
            TaskValidationError: If validation fails
            TaskAccessError: If user doesn't have access
        """
        # Validate
        is_valid, errors, warnings = self.validate_task(data)
        if not is_valid:
            raise TaskValidationError("; ".join(errors))

        # Check write permission
        if not self.rbac.has_permission("tasks:write"):
            raise TaskAccessError("No permission to create tasks")

        # Create task
        task = Task(
            project_id=data.project_id,
            title=data.title,
            description=data.description,
            status=data.status,
            priority=data.priority,
            estimate_hours=data.estimate_hours,
            assignee_id=data.assignee_id,
            due_date=data.due_date,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)

        # Audit log
        self._create_audit_log(
            action=AuditAction.TASK_CREATE,
            resource_type="task",
            resource_id=task.id,
            payload={
                "action": "create",
                "title": data.title,
                "project_id": data.project_id,
                "status": data.status.value,
                "priority": data.priority.value,
            }
        )

        return task

    def update_task(self, task_id: int, data: TaskUpdate) -> Task:
        """
        Update a task.

        Args:
            task_id: ID of task to update
            data: TaskUpdate schema with changes

        Returns:
            Updated Task object

        Raises:
            TaskAccessError: If user doesn't have access
            TaskValidationError: If validation fails
        """
        # Check access
        task = self._check_task_access(task_id)

        # Check write permission
        if not self.rbac.has_permission("tasks:write"):
            raise TaskAccessError("No permission to update tasks")

        # Validate updates
        update_data = TaskCreate(
            project_id=data.project_id if data.project_id is not None else task.project_id,
            title=data.title if data.title is not None else task.title,
            description=data.description if data.description is not None else task.description,
            status=data.status if data.status is not None else task.status,
            priority=data.priority if data.priority is not None else task.priority,
            estimate_hours=data.estimate_hours if data.estimate_hours is not None else task.estimate_hours,
            assignee_id=data.assignee_id if data.assignee_id is not None else task.assignee_id,
            due_date=data.due_date if data.due_date is not None else task.due_date,
        )

        is_valid, errors, warnings = self.validate_task(update_data, is_update=True)
        if not is_valid:
            raise TaskValidationError("; ".join(errors))

        # Apply updates
        changes = {}
        update_dict = data.model_dump(exclude_unset=True)

        for field, value in update_dict.items():
            if value is not None:
                old_value = getattr(task, field)
                setattr(task, field, value)
                changes[field] = {"old": str(old_value) if old_value else None, "new": str(value) if value else None}

        task.updated_at = datetime.utcnow()

        # Update completed_at if status changed to DONE
        if data.status == TaskStatus.DONE and task.status != TaskStatus.DONE:
            task.completed_at = datetime.utcnow()
        elif data.status and data.status != TaskStatus.DONE:
            task.completed_at = None

        self.db.commit()
        self.db.refresh(task)

        # Audit log
        if changes:
            self._create_audit_log(
                action=AuditAction.TASK_UPDATE,
                resource_type="task",
                resource_id=task.id,
                payload={"action": "update", "changes": changes}
            )

        return task

    def delete_task(self, task_id: int) -> Task:
        """
        Delete a task.

        Args:
            task_id: ID of task to delete

        Returns:
            Deleted Task object

        Raises:
            TaskAccessError: If user doesn't have access
        """
        # Check access
        task = self._check_task_access(task_id)

        # Check delete permission
        if not self.rbac.has_permission("tasks:delete"):
            raise TaskAccessError("No permission to delete tasks")

        # Store info for audit
        task_info = {
            "id": task.id,
            "title": task.title,
            "project_id": task.project_id,
        }

        # Delete task (time logs will be cascade deleted)
        self.db.delete(task)
        self.db.commit()

        # Audit log
        self._create_audit_log(
            action=AuditAction.TASK_DELETE,
            resource_type="task",
            resource_id=task_id,
            payload={"action": "delete", "task": task_info}
        )

        return task

    def get_task(self, task_id: int) -> Task:
        """
        Get a task by ID.

        Args:
            task_id: ID of task to get

        Returns:
            Task object

        Raises:
            TaskAccessError: If user doesn't have access
        """
        return self._check_task_access(task_id)

    def get_tasks_list(self, params: TaskListParams) -> Tuple[List[Task], int]:
        """
        Get list of tasks with filters.

        Args:
            params: TaskListParams with filters

        Returns:
            Tuple of (tasks list, total count)
        """
        query = self.db.query(Task).options(
            joinedload(Task.project),
            joinedload(Task.assignee),
        )

        # Apply scope-based filtering
        query = self.rbac.filter_tasks_by_scope(query)

        # Apply filters
        if params.project_id:
            query = query.filter(Task.project_id == params.project_id)

        if params.status:
            query = query.filter(Task.status == params.status)

        if params.priority:
            query = query.filter(Task.priority == params.priority)

        if params.assignee_id:
            query = query.filter(Task.assignee_id == params.assignee_id)

        if params.due_date_from:
            query = query.filter(Task.due_date >= params.due_date_from)

        if params.due_date_to:
            # Add one day to include the entire end date
            end_date = params.due_date_to + timedelta(days=1)
            query = query.filter(Task.due_date < end_date)

        if params.created_from:
            query = query.filter(Task.created_at >= params.created_from)

        if params.created_to:
            query = query.filter(Task.created_at <= params.created_to)

        # Get total count
        total = query.count()

        # Apply pagination
        tasks = query.offset(params.skip).limit(params.limit).all()

        return tasks, total

    # ==================== Task Assignment and Status ====================

    def assign_task(self, task_id: int, data: TaskAssignRequest) -> Task:
        """
        Assign a task to a user.

        Args:
            task_id: ID of task to assign
            data: TaskAssignRequest with assignee_id

        Returns:
            Updated Task object

        Raises:
            TaskAccessError: If user doesn't have access
            TaskValidationError: If assignee is invalid
        """
        # Check access
        task = self._check_task_access(task_id)

        # Check write permission
        if not self.rbac.has_permission("tasks:write"):
            raise TaskAccessError("No permission to assign tasks")

        # Validate assignee
        assignee = self.db.query(User).filter(User.id == data.assignee_id).first()
        if not assignee:
            raise TaskValidationError(f"User {data.assignee_id} not found")

        if not assignee.is_active:
            raise TaskValidationError(f"User {data.assignee_id} is not active")

        # Check if assignee has access to the project
        if task.project_id not in self.rbac.accessible_project_ids:
            raise TaskValidationError("Assignee must have access to the project")

        # Store old assignee for audit
        old_assignee_id = task.assignee_id

        # Update assignee
        task.assignee_id = data.assignee_id
        task.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(task)

        # Audit log
        self._create_audit_log(
            action=AuditAction.TASK_ASSIGN,
            resource_type="task",
            resource_id=task.id,
            payload={
                "action": "assign",
                "old_assignee_id": old_assignee_id,
                "new_assignee_id": data.assignee_id,
                "assignee_name": assignee.name,
            }
        )

        return task

    def change_task_status(self, task_id: int, data: TaskStatusChangeRequest) -> Task:
        """
        Change task status.

        Args:
            task_id: ID of task to update
            data: TaskStatusChangeRequest with new status

        Returns:
            Updated Task object

        Raises:
            TaskAccessError: If user doesn't have access
        """
        # Check access
        task = self._check_task_access(task_id)

        # Check write permission
        if not self.rbac.has_permission("tasks:write"):
            raise TaskAccessError("No permission to change task status")

        # Store old status
        old_status = task.status

        # Update status
        task.status = data.status
        task.updated_at = datetime.utcnow()

        # Update completed_at if status changed to DONE
        if data.status == TaskStatus.DONE and old_status != TaskStatus.DONE:
            task.completed_at = datetime.utcnow()
        elif data.status != TaskStatus.DONE:
            task.completed_at = None

        self.db.commit()
        self.db.refresh(task)

        # Audit log
        self._create_audit_log(
            action=AuditAction.TASK_STATUS_CHANGE,
            resource_type="task",
            resource_id=task.id,
            payload={
                "action": "status_change",
                "old_status": old_status.value,
                "new_status": data.status.value,
                "comment": data.comment,
            }
        )

        return task

    # ==================== Task Analytics ====================

    def get_task_analytics(self, params: TaskAnalyticsParams) -> Dict[str, Any]:
        """
        Get task analytics.

        Args:
            params: TaskAnalyticsParams with filters

        Returns:
            Dictionary with analytics data
        """
        # Build base query
        query = self.db.query(Task).options(
            joinedload(Task.project),
            joinedload(Task.assignee),
        )

        # Apply scope-based filtering
        query = self.rbac.filter_tasks_by_scope(query)

        # Apply filters
        if params.project_id:
            query = query.filter(Task.project_id == params.project_id)

        if params.status:
            query = query.filter(Task.status == params.status)

        if params.assignee_id:
            query = query.filter(Task.assignee_id == params.assignee_id)

        if params.date_from:
            query = query.filter(Task.created_at >= datetime.combine(params.date_from, datetime.min.time()))

        if params.date_to:
            end_date = params.date_to + timedelta(days=1)
            query = query.filter(Task.created_at < datetime.combine(end_date, datetime.min.time()))

        tasks = query.all()

        # Calculate analytics
        total_tasks = len(tasks)
        completed_tasks = sum(1 for t in tasks if t.status == TaskStatus.DONE)
        in_progress_tasks = sum(1 for t in tasks if t.status == TaskStatus.IN_PROGRESS)

        # Calculate hours
        total_estimate = sum(t.estimate_hours or Decimal("0") for t in tasks)
        total_actual = Decimal("0")

        if params.include_timelogs:
            task_ids = [t.id for t in tasks]
            if task_ids:
                result = self.db.query(func.sum(TimeLog.hours)).filter(
                    TimeLog.task_id.in_(task_ids)
                ).first()
                total_actual = result[0] or Decimal("0")

        overall_variance = total_estimate - total_actual if total_estimate else None

        # Status breakdown
        status_breakdown = []
        for status in TaskStatus:
            status_tasks = [t for t in tasks if t.status == status]
            if status_tasks:
                status_estimate = sum(t.estimate_hours or Decimal("0") for t in status_tasks)
                status_actual = Decimal("0")
                if params.include_timelogs:
                    status_task_ids = [t.id for t in status_tasks]
                    if status_task_ids:
                        result = self.db.query(func.sum(TimeLog.hours)).filter(
                            TimeLog.task_id.in_(status_task_ids)
                        ).first()
                        status_actual = result[0] or Decimal("0")

                status_breakdown.append({
                    "status": status,
                    "status_display": self._get_status_display(status),
                    "count": len(status_tasks),
                    "total_estimate_hours": status_estimate if status_estimate else None,
                    "total_actual_hours": status_actual if status_actual else None,
                })

        # Priority breakdown
        priority_breakdown = []
        for priority in TaskPriority:
            priority_tasks = [t for t in tasks if t.priority == priority]
            if priority_tasks:
                priority_breakdown.append({
                    "priority": priority,
                    "count": len(priority_tasks),
                })

        # Project breakdown
        projects_dict: Dict[int, Dict[str, Any]] = {}
        for task in tasks:
            pid = task.project_id
            if pid not in projects_dict:
                projects_dict[pid] = {
                    "project_id": pid,
                    "project_name": task.project.name if task.project else "Unknown",
                    "project_code": task.project.code if task.project else "Unknown",
                    "tasks": [],
                }
            projects_dict[pid]["tasks"].append(task)

        projects = []
        for pid, pdata in projects_dict.items():
            project_tasks = pdata["tasks"]
            total_tasks_proj = len(project_tasks)
            completed_proj = sum(1 for t in project_tasks if t.status == TaskStatus.DONE)
            in_progress_proj = sum(1 for t in project_tasks if t.status == TaskStatus.IN_PROGRESS)

            estimate_proj = sum(t.estimate_hours or Decimal("0") for t in project_tasks)
            actual_proj = Decimal("0")
            if params.include_timelogs:
                proj_task_ids = [t.id for t in project_tasks]
                if proj_task_ids:
                    result = self.db.query(func.sum(TimeLog.hours)).filter(
                        TimeLog.task_id.in_(proj_task_ids)
                    ).first()
                    actual_proj = result[0] or Decimal("0")

            variance_proj = estimate_proj - actual_proj if estimate_proj else None

            # Status breakdown for project
            proj_status_breakdown = []
            for status in TaskStatus:
                status_tasks_proj = [t for t in project_tasks if t.status == status]
                if status_tasks_proj:
                    proj_status_breakdown.append({
                        "status": status,
                        "status_display": self._get_status_display(status),
                        "count": len(status_tasks_proj),
                    })

            projects.append({
                "project_id": pid,
                "project_name": pdata["project_name"],
                "project_code": pdata["project_code"],
                "total_tasks": total_tasks_proj,
                "completed_tasks": completed_proj,
                "in_progress_tasks": in_progress_proj,
                "total_estimate_hours": estimate_proj if estimate_proj else None,
                "total_actual_hours": actual_proj if actual_proj else None,
                "hours_variance": variance_proj,
                "is_over_budget": actual_proj > estimate_proj if estimate_proj else False,
                "status_breakdown": proj_status_breakdown,
            })

        # Estimate vs Actual for individual tasks
        over_budget_tasks = []
        under_budget_tasks = []

        if params.include_timelogs:
            for task in tasks:
                if task.estimate_hours is not None:
                    actual = self._calculate_actual_hours(task.id)
                    variance = task.estimate_hours - actual
                    is_over = actual > task.estimate_hours

                    task_data = {
                        "task_id": task.id,
                        "task_title": task.title,
                        "estimate_hours": task.estimate_hours,
                        "actual_hours": actual,
                        "variance": variance,
                        "is_over_budget": is_over,
                    }

                    if is_over and task.estimate_hours > 0:
                        task_data["over_budget_percentage"] = ((actual - task.estimate_hours) / task.estimate_hours * 100).quantize(Decimal("0.01"))
                        over_budget_tasks.append(task_data)
                    elif not is_over and actual > 0:
                        under_budget_tasks.append(task_data)

        # Sort by variance
        over_budget_tasks.sort(key=lambda x: x["variance"], reverse=True)
        under_budget_tasks.sort(key=lambda x: x["variance"])

        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "in_progress_tasks": in_progress_tasks,
            "total_estimate_hours": total_estimate if total_estimate else None,
            "total_actual_hours": total_actual if total_actual else None,
            "overall_variance": overall_variance,
            "status_breakdown": status_breakdown,
            "priority_breakdown": priority_breakdown,
            "projects": projects,
            "over_budget_tasks": over_budget_tasks,
            "under_budget_tasks": under_budget_tasks,
            "period_from": params.date_from,
            "period_to": params.date_to,
        }

    # ==================== TimeLog Operations ====================

    def create_timelog(self, data: TimeLogCreate) -> TimeLog:
        """
        Create a new time log entry.

        Args:
            data: TimeLogCreate schema with timelog details

        Returns:
            Created TimeLog object

        Raises:
            TimeLogValidationError: If validation fails
            TaskAccessError: If user doesn't have access
        """
        # Validate
        errors = []
        warnings = []

        # Check project access
        if not self.rbac.can_access_project(data.project_id):
            errors.append("No access to this project")

        # Check task if provided
        if data.task_id:
            task = self.db.query(Task).filter(Task.id == data.task_id).first()
            if not task:
                errors.append(f"Task {data.task_id} not found")
            elif task.project_id != data.project_id:
                errors.append("Task does not belong to the specified project")
            elif not self.rbac.can_access_task(data.task_id):
                errors.append("No access to this task")

        # Check date
        if data.date > date.today():
            errors.append("Date cannot be in the future")

        # Check hours
        if data.hours <= 0 or data.hours > 24:
            errors.append("Hours must be between 0 and 24")

        if errors:
            raise TimeLogValidationError("; ".join(errors))

        # Check write permission
        if not self.rbac.has_permission("timelogs:write"):
            raise TaskAccessError("No permission to create time logs")

        # Create time log
        timelog = TimeLog(
            user_id=self.user.id,
            task_id=data.task_id,
            project_id=data.project_id,
            date=datetime.combine(data.date, datetime.min.time()),
            hours=data.hours,
            comment=data.comment,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        self.db.add(timelog)
        self.db.commit()
        self.db.refresh(timelog)

        # Audit log
        self._create_audit_log(
            action=AuditAction.TIMELOG_CREATE,
            resource_type="timelog",
            resource_id=timelog.id,
            payload={
                "action": "create",
                "task_id": data.task_id,
                "project_id": data.project_id,
                "date": data.date.isoformat(),
                "hours": str(data.hours),
            }
        )

        return timelog

    def get_timelogs(self, params: TimeLogListParams) -> Tuple[List[TimeLog], int]:
        """
        Get list of time logs with filters.

        Args:
            params: TimeLogListParams with filters

        Returns:
            Tuple of (timelogs list, total count)
        """
        query = self.db.query(TimeLog).options(
            joinedload(TimeLog.user),
            joinedload(TimeLog.task).joinedload(Task.project),
            joinedload(TimeLog.project),
        )

        # Apply scope-based filtering
        query = self.rbac.filter_time_logs_by_scope(query)

        # Apply filters
        if params.period_from:
            query = query.filter(TimeLog.date >= params.period_from)

        if params.period_to:
            end_date = params.period_to + timedelta(days=1)
            query = query.filter(TimeLog.date < end_date)

        if params.project_id:
            query = query.filter(TimeLog.project_id == params.project_id)

        if params.employee_id:
            query = query.filter(TimeLog.user_id == params.employee_id)

        if params.task_id:
            query = query.filter(TimeLog.task_id == params.task_id)

        if params.week:
            week_start, week_end = self._get_week_dates(params.week)
            query = query.filter(
                and_(TimeLog.date >= week_start, TimeLog.date <= week_end)
            )

        # Get total count
        total = query.count()

        # Apply pagination
        timelogs = query.offset(params.skip).limit(params.limit).all()

        return timelogs, total

    def delete_timelog(self, timelog_id: int) -> TimeLog:
        """
        Delete a time log entry.

        Args:
            timelog_id: ID of time log to delete

        Returns:
            Deleted TimeLog object

        Raises:
            TaskAccessError: If user doesn't have access
        """
        timelog = self.db.query(TimeLog).options(
            joinedload(TimeLog.user),
            joinedload(TimeLog.task),
            joinedload(TimeLog.project),
        ).filter(TimeLog.id == timelog_id).first()

        if not timelog:
            raise TaskAccessError("Time log not found")

        # Check if user owns this timelog or has delete permission
        if timelog.user_id != self.user.id and not self.rbac.has_permission("timelogs:delete"):
            raise TaskAccessError("No permission to delete this time log")

        # Store info for audit
        timelog_info = {
            "id": timelog.id,
            "user_id": timelog.user_id,
            "task_id": timelog.task_id,
            "project_id": timelog.project_id,
            "hours": str(timelog.hours),
        }

        self.db.delete(timelog)
        self.db.commit()

        # Audit log
        self._create_audit_log(
            action=AuditAction.TIMELOG_DELETE,
            resource_type="timelog",
            resource_id=timelog_id,
            payload={"action": "delete", "timelog": timelog_info}
        )

        return timelog

    def get_timelogs_for_week(self, week: str) -> Dict[str, Any]:
        """
        Get time logs for a specific week (for weekly report pre-fill).

        Args:
            week: Week in ISO format (YYYY-WNN)

        Returns:
            Dictionary with weekly time log data
        """
        week_start, week_end = self._get_week_dates(week)

        # Build query
        query = self.db.query(TimeLog).options(
            joinedload(TimeLog.task).joinedload(Task.project),
            joinedload(TimeLog.project),
        ).filter(
            and_(
                TimeLog.date >= week_start,
                TimeLog.date <= week_end,
                TimeLog.user_id == self.user.id,
            )
        ).order_by(TimeLog.date)

        timelogs = query.all()

        # Build entries
        entries = []
        by_project: Dict[int, Dict[str, Any]] = {}
        by_task: Dict[int, Dict[str, Any]] = {}
        total_hours = Decimal("0")

        for tl in timelogs:
            entry = {
                "date": tl.date.date(),
                "task_id": tl.task_id,
                "task_title": tl.task.title if tl.task else None,
                "hours": tl.hours,
                "comment": tl.comment,
            }
            entries.append(entry)
            total_hours += tl.hours

            # Aggregate by project
            pid = tl.project_id
            if pid not in by_project:
                by_project[pid] = {
                    "project_id": pid,
                    "project_name": tl.project.name if tl.project else "Unknown",
                    "total_hours": Decimal("0"),
                }
            by_project[pid]["total_hours"] += tl.hours

            # Aggregate by task
            if tl.task_id:
                if tl.task_id not in by_task:
                    by_task[tl.task_id] = {
                        "task_id": tl.task_id,
                        "task_title": tl.task.title if tl.task else "Unknown",
                        "total_hours": Decimal("0"),
                    }
                by_task[tl.task_id]["total_hours"] += tl.hours

        return {
            "week": week,
            "week_start": week_start,
            "week_end": week_end,
            "total_hours": total_hours,
            "entries": entries,
            "by_project": by_project,
            "by_task": by_task,
        }

    def _get_week_dates(self, week_str: str) -> Tuple[date, date]:
        """
        Get Monday and Sunday dates for a given ISO week.

        Args:
            week_str: Week in format YYYY-WNN

        Returns:
            Tuple of (week_start_date, week_end_date)
        """
        try:
            year, week = week_str.split('-W')
            week_num = int(week)
            # Get the Monday of the specified week
            jan_4 = date(int(year), 1, 4)
            # Find the Monday of week 1
            week_1_monday = jan_4 - timedelta(days=jan_4.weekday())
            # Calculate the Monday of the requested week
            week_start = week_1_monday + timedelta(weeks=week_num - 1)
            week_end = week_start + timedelta(days=6)
            return week_start, week_end
        except Exception as e:
            raise TimeLogValidationError(f"Invalid week format: {week_str}") from e
