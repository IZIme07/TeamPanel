"""
Tasks API endpoints for TeamPanel.
Handles task management with scope-based filtering and RBAC.
"""
from datetime import datetime, date
from decimal import Decimal
from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, RoleName
from app.models.task import Task, TaskStatus, TaskPriority
from app.services.task import (
    TaskService,
    TaskValidationError,
    TaskAccessError,
)
from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListItem,
    TaskListResponse,
    TaskListParams,
    TaskAssignRequest,
    TaskStatusChangeRequest,
    TaskAnalyticsParams,
    TaskAnalyticsResponse,
    TaskStatusCount,
    TaskPriorityCount,
    ProjectTaskAnalytics,
    TaskEstimateVsActual,
)
from app.schemas.rbac import Scope
from app.api.deps import (
    CurrentUser,
    DBSession,
    require_permission,
)


router = APIRouter(prefix="/tasks", tags=["Tasks"])


def get_task_service(
    db: DBSession,
    current_user: CurrentUser
) -> TaskService:
    """Get task service instance."""
    return TaskService(db, current_user)


def _build_task_response(task: Task, service: TaskService) -> TaskResponse:
    """Build task response with all details."""
    # Calculate actual hours
    actual_hours = service._calculate_actual_hours(task.id)
    estimate_hours = task.estimate_hours or Decimal("0")
    variance = estimate_hours - actual_hours if task.estimate_hours else None

    # Check if overdue
    is_overdue = False
    if task.due_date and task.status != TaskStatus.DONE:
        is_overdue = task.due_date < datetime.utcnow()

    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        project_name=task.project.name if task.project else None,
        project_code=task.project.code if task.project else None,
        title=task.title,
        description=task.description,
        status=task.status,
        status_display=service._get_status_display(task.status),
        priority=task.priority,
        estimate_hours=task.estimate_hours,
        actual_hours=actual_hours if actual_hours else None,
        assignee_id=task.assignee_id,
        assignee_name=task.assignee.name if task.assignee else None,
        due_date=task.due_date,
        is_overdue=is_overdue,
        hours_variance=variance,
        created_at=task.created_at,
        updated_at=task.updated_at,
        completed_at=task.completed_at,
    )


def _build_task_list_item(task: Task, service: TaskService) -> TaskListItem:
    """Build task list item."""
    # Calculate actual hours
    actual_hours = service._calculate_actual_hours(task.id)

    # Check if overdue
    is_overdue = False
    if task.due_date and task.status != TaskStatus.DONE:
        is_overdue = task.due_date < datetime.utcnow()

    return TaskListItem(
        id=task.id,
        project_id=task.project_id,
        project_name=task.project.name if task.project else None,
        project_code=task.project.code if task.project else None,
        title=task.title,
        status=task.status,
        status_display=service._get_status_display(task.status),
        priority=task.priority,
        estimate_hours=task.estimate_hours,
        actual_hours=actual_hours if actual_hours else None,
        assignee_id=task.assignee_id,
        assignee_name=task.assignee.name if task.assignee else None,
        due_date=task.due_date,
        is_overdue=is_overdue,
        created_at=task.created_at,
    )


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    current_user: CurrentUser,
    db: DBSession,
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    status_filter: Optional[TaskStatus] = Query(default=None, alias="status", description="Filter by status"),
    priority: Optional[TaskPriority] = Query(default=None, description="Filter by priority"),
    assignee_id: Optional[int] = Query(default=None, gt=0, description="Filter by assignee ID"),
    due_date_from: Optional[date] = Query(default=None, description="Filter due dates from"),
    due_date_to: Optional[date] = Query(default=None, description="Filter due dates to"),
    skip: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(default=100, ge=1, le=500, description="Maximum records"),
    task_service: TaskService = Depends(get_task_service),
):
    """
    List tasks with filters.

    **Query Parameters:**
    - `project_id`: Filter by project ID
    - `status`: Filter by status (backlog, todo, in_progress, in_review, done, blocked, cancelled)
    - `priority`: Filter by priority (low, medium, high, critical)
    - `assignee_id`: Filter by assignee user ID
    - `due_date_from`: Filter due dates from
    - `due_date_to`: Filter due dates to
    - `skip`: Pagination offset
    - `limit`: Maximum records to return (max 500)

    **Scope-based filtering:**
    - Employees see only their assigned tasks
    - PMs see all tasks in their projects
    - Admins/SuperAdmins see all tasks

    **Permissions:** `tasks:read`
    """
    params = TaskListParams(
        project_id=project_id,
        status=status_filter,
        priority=priority,
        assignee_id=assignee_id,
        due_date_from=due_date_from,
        due_date_to=due_date_to,
        skip=skip,
        limit=limit,
    )

    tasks, total = task_service.get_tasks_list(params)

    items = [_build_task_list_item(t, task_service) for t in tasks]

    return TaskListResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    data: TaskCreate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Create a new task.

    **Request Body:**
    - `project_id`: Project ID (must be accessible to user)
    - `title`: Task title (1-255 characters)
    - `description`: Optional task description (max 10000 characters)
    - `status`: Task status (default: todo)
    - `priority`: Task priority (default: medium)
    - `estimate_hours`: Estimated hours (>= 0, optional)
    - `assignee_id`: Optional assignee user ID
    - `due_date`: Optional due date

    **Validations:**
    - Project must exist and be accessible
    - Estimate hours must be >= 0
    - Assignee must exist and be active
    - Warning if due date is in the past

    **Permissions:** `tasks:write`
    """
    try:
        task = task_service.create_task(data)
    except TaskValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except TaskAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    task = task_service.get_task(task.id)
    return _build_task_response(task, task_service)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    current_user: CurrentUser,
    db: DBSession,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Get task details by ID.

    **Path Parameters:**
    - `task_id`: Task ID

    **Response includes:**
    - All task details
    - Project name and code
    - Assignee name
    - Actual hours from time logs
    - Hours variance (estimate - actual)
    - Overdue status

    **Permissions:** `tasks:read` + access check
    """
    try:
        task = task_service.get_task(task_id)
    except TaskAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    return _build_task_response(task, task_service)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Update a task.

    **Path Parameters:**
    - `task_id`: Task ID

    **Request Body:** (all fields optional)
    - `title`: New title
    - `description`: New description
    - `status`: New status
    - `priority`: New priority
    - `estimate_hours`: New estimate
    - `assignee_id`: New assignee
    - `due_date`: New due date

    **Restrictions:**
    - User must have write access to the task
    - Same validations apply as for creation

    **Permissions:** `tasks:write` + access check
    """
    try:
        task = task_service.update_task(task_id, data)
    except TaskValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except TaskAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    task = task_service.get_task(task.id)
    return _build_task_response(task, task_service)


@router.delete("/{task_id}", response_model=dict)
async def delete_task(
    task_id: int,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Delete a task.

    **Path Parameters:**
    - `task_id`: Task ID

    **Restrictions:**
    - User must have delete permission
    - Time logs will be cascade deleted

    **Permissions:** `tasks:delete` + access check
    """
    try:
        task_service.delete_task(task_id)
    except TaskAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    return {
        "message": "Task deleted successfully",
        "task_id": task_id,
    }


@router.post("/{task_id}/assign", response_model=TaskResponse)
async def assign_task(
    task_id: int,
    data: TaskAssignRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Assign a task to a user.

    **Path Parameters:**
    - `task_id`: Task ID

    **Request Body:**
    - `assignee_id`: User ID to assign the task to

    **Restrictions:**
    - Assignee must exist and be active
    - Assignee should have access to the project

    **Permissions:** `tasks:write` + access check
    """
    try:
        task = task_service.assign_task(task_id, data)
    except TaskValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except TaskAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    task = task_service.get_task(task.id)
    return _build_task_response(task, task_service)


@router.post("/{task_id}/status", response_model=TaskResponse)
async def change_task_status(
    task_id: int,
    data: TaskStatusChangeRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Change task status.

    **Path Parameters:**
    - `task_id`: Task ID

    **Request Body:**
    - `status`: New status (backlog, todo, in_progress, in_review, done, blocked, cancelled)
    - `comment`: Optional comment for the status change

    **Effects:**
    - If status changes to "done", completed_at is set
    - If status changes from "done", completed_at is cleared

    **Permissions:** `tasks:write` + access check
    """
    try:
        task = task_service.change_task_status(task_id, data)
    except TaskAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    task = task_service.get_task(task.id)
    return _build_task_response(task, task_service)


@router.get("/analytics/summary", response_model=TaskAnalyticsResponse)
async def get_task_analytics(
    current_user: CurrentUser,
    db: DBSession,
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    status_filter: Optional[TaskStatus] = Query(default=None, alias="status", description="Filter by status"),
    assignee_id: Optional[int] = Query(default=None, gt=0, description="Filter by assignee ID"),
    date_from: Optional[date] = Query(default=None, description="Filter from date"),
    date_to: Optional[date] = Query(default=None, description="Filter to date"),
    include_timelogs: bool = Query(default=True, description="Include timelog-based analytics"),
    task_service: TaskService = Depends(get_task_service),
):
    """
    Get task analytics.

    **Query Parameters:**
    - `project_id`: Filter by project ID
    - `status`: Filter by status
    - `assignee_id`: Filter by assignee ID
    - `date_from`: Filter from date
    - `date_to`: Filter to date
    - `include_timelogs`: Include timelog-based analytics (default: true)

    **Response includes:**
    - Total tasks, completed tasks, in-progress tasks
    - Total estimated and actual hours
    - Overall variance (estimate - actual)
    - Status breakdown with counts and hours
    - Priority breakdown
    - Analytics by project
    - Over-budget tasks (actual > estimate)
    - Under-budget tasks (actual < estimate)

    **Estimate vs Actual:**
    - Variance = estimate - actual (positive = under budget, negative = over budget)
    - Over-budget percentage calculated for tasks where actual > estimate

    **Permissions:** `tasks:read` + scope filtering
    """
    params = TaskAnalyticsParams(
        project_id=project_id,
        status=status_filter,
        assignee_id=assignee_id,
        date_from=date_from,
        date_to=date_to,
        include_timelogs=include_timelogs,
    )

    analytics = task_service.get_task_analytics(params)

    return TaskAnalyticsResponse(**analytics)
