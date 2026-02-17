"""
TimeLogs API endpoints for TeamPanel.
Handles time tracking with scope-based filtering and RBAC.
"""
from datetime import datetime, date
from decimal import Decimal
from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, RoleName
from app.models.task import TimeLog, Task
from app.services.task import (
    TaskService,
    TimeLogValidationError,
    TaskAccessError,
)
from app.schemas.task import (
    TimeLogCreate,
    TimeLogResponse,
    TimeLogListItem,
    TimeLogListResponse,
    TimeLogListParams,
    TimeLogWeeklyPrefill,
    TimeLogWeeklyEntry,
    TimeLogDeleteResponse,
)
from app.schemas.rbac import Scope
from app.api.deps import (
    CurrentUser,
    DBSession,
    require_permission,
)


router = APIRouter(prefix="/timelogs", tags=["TimeLogs"])


def get_task_service(
    db: DBSession,
    current_user: CurrentUser
) -> TaskService:
    """Get task service instance."""
    return TaskService(db, current_user)


def _build_timelog_response(timelog: TimeLog) -> TimeLogResponse:
    """Build time log response with all details."""
    return TimeLogResponse(
        id=timelog.id,
        user_id=timelog.user_id,
        user_name=timelog.user.name if timelog.user else None,
        task_id=timelog.task_id,
        task_title=timelog.task.title if timelog.task else None,
        project_id=timelog.project_id,
        project_name=timelog.project.name if timelog.project else None,
        project_code=timelog.project.code if timelog.project else None,
        work_date=timelog.date.date(),
        hours=timelog.hours,
        comment=timelog.comment,
        created_at=timelog.created_at,
        updated_at=timelog.updated_at,
    )


def _build_timelog_list_item(timelog: TimeLog) -> TimeLogListItem:
    """Build time log list item."""
    return TimeLogListItem(
        id=timelog.id,
        user_id=timelog.user_id,
        user_name=timelog.user.name if timelog.user else None,
        task_id=timelog.task_id,
        task_title=timelog.task.title if timelog.task else None,
        project_id=timelog.project_id,
        project_name=timelog.project.name if timelog.project else None,
        work_date=timelog.date.date(),
        hours=timelog.hours,
        comment=timelog.comment,
        created_at=timelog.created_at,
    )


@router.get("", response_model=TimeLogListResponse)
async def list_timelogs(
    current_user: CurrentUser,
    db: DBSession,
    period_from: Optional[date] = Query(default=None, description="Filter from date"),
    period_to: Optional[date] = Query(default=None, description="Filter to date"),
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    employee_id: Optional[int] = Query(default=None, gt=0, description="Filter by employee/user ID"),
    task_id: Optional[int] = Query(default=None, gt=0, description="Filter by task ID"),
    week: Optional[str] = Query(default=None, pattern=r'^\d{4}-W\d{2}$', description="Filter by ISO week (YYYY-WNN)"),
    skip: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(default=100, ge=1, le=500, description="Maximum records"),
    task_service: TaskService = Depends(get_task_service),
):
    """
    List time logs with filters.

    **Query Parameters:**
    - `period_from`: Filter from date
    - `period_to`: Filter to date
    - `project_id`: Filter by project ID
    - `employee_id`: Filter by employee/user ID
    - `task_id`: Filter by task ID
    - `week`: Filter by ISO week (YYYY-WNN)
    - `skip`: Pagination offset
    - `limit`: Maximum records to return (max 500)

    **Scope-based filtering:**
    - Employees see only their own time logs
    - PMs see time logs in their projects
    - Admins/Finance/SuperAdmins see all time logs

    **Permissions:** `timelogs:read`
    """
    params = TimeLogListParams(
        period_from=period_from,
        period_to=period_to,
        project_id=project_id,
        employee_id=employee_id,
        task_id=task_id,
        week=week,
        skip=skip,
        limit=limit,
    )

    timelogs, total = task_service.get_timelogs(params)

    items = [_build_timelog_list_item(tl) for tl in timelogs]

    return TimeLogListResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=TimeLogResponse, status_code=status.HTTP_201_CREATED)
async def create_timelog(
    data: TimeLogCreate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Create a new time log entry.

    **Request Body:**
    - `task_id`: Optional task ID (if logging time to a specific task)
    - `project_id`: Project ID (required, must be accessible to user)
    - `date`: Date of work (cannot be in the future)
    - `hours`: Hours worked (0 < hours <= 24, supports decimals)
    - `comment`: Optional comment about the work (max 2000 characters)

    **Validations:**
    - Date cannot be in the future
    - Hours must be between 0 and 24
    - Project must exist and be accessible
    - If task_id is provided, task must belong to the project

    **Permissions:** `timelogs:write`
    """
    try:
        timelog = task_service.create_timelog(data)
    except TimeLogValidationError as e:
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
    from sqlalchemy.orm import joinedload
    timelog = db.query(TimeLog).options(
        joinedload(TimeLog.user),
        joinedload(TimeLog.task),
        joinedload(TimeLog.project),
    ).filter(TimeLog.id == timelog.id).first()

    return _build_timelog_response(timelog)


@router.delete("/{timelog_id}", response_model=TimeLogDeleteResponse)
async def delete_timelog(
    timelog_id: int,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    task_service: TaskService = Depends(get_task_service),
):
    """
    Delete a time log entry.

    **Path Parameters:**
    - `timelog_id`: TimeLog ID

    **Restrictions:**
    - Only the owner can delete their time log
    - Users with `timelogs:delete` permission can delete any

    **Permissions:** `timelogs:delete` or ownership
    """
    try:
        deleted_timelog = task_service.delete_timelog(timelog_id)
    except TaskAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    return TimeLogDeleteResponse(
        message="Time log deleted successfully",
        time_log_id=timelog_id,
        deleted_hours=deleted_timelog.hours,
    )


@router.get("/week", response_model=TimeLogWeeklyPrefill)
async def get_timelogs_for_week(
    current_user: CurrentUser,
    db: DBSession,
    week: str = Query(..., pattern=r'^\d{4}-W\d{2}$', description="ISO week format (YYYY-WNN)"),
    task_service: TaskService = Depends(get_task_service),
):
    """
    Get time logs for a specific week (for weekly report pre-fill).

    **Query Parameters:**
    - `week`: Week in ISO format (YYYY-WNN), e.g., "2024-W01"

    **Response includes:**
    - Week start and end dates
    - Total hours for the week
    - Daily entries with task information
    - Aggregation by project
    - Aggregation by task

    **Use case:**
    This endpoint is designed to pre-fill weekly reports with existing
    time log data. Users can see what they've already logged and
    avoid duplicate entries.

    **Permissions:** `timelogs:read` (returns only current user's logs)
    """
    try:
        weekly_data = task_service.get_timelogs_for_week(week)
    except TimeLogValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Build entries
    entries = [
        TimeLogWeeklyEntry(
            work_date=e["date"],
            task_id=e["task_id"],
            task_title=e["task_title"],
            hours=e["hours"],
            comment=e["comment"],
        )
        for e in weekly_data["entries"]
    ]

    return TimeLogWeeklyPrefill(
        week=weekly_data["week"],
        week_start=weekly_data["week_start"],
        week_end=weekly_data["week_end"],
        total_hours=weekly_data["total_hours"],
        entries=entries,
        by_project=weekly_data["by_project"],
        by_task=weekly_data["by_task"],
    )


@router.get("/stats/summary")
async def get_timelog_summary(
    current_user: CurrentUser,
    db: DBSession,
    period_from: Optional[date] = Query(default=None, description="Filter from date"),
    period_to: Optional[date] = Query(default=None, description="Filter to date"),
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    task_service: TaskService = Depends(get_task_service),
):
    """
    Get time log summary statistics.

    **Query Parameters:**
    - `period_from`: Filter from date
    - `period_to`: Filter to date
    - `project_id`: Filter by project ID

    **Response includes:**
    - Total hours logged
    - Hours by project
    - Hours by task
    - Daily totals

    **Permissions:** `timelogs:read` + scope filtering
    """
    from sqlalchemy import func
    from app.models.task import TimeLog as TimeLogModel

    # Build base query with scope filtering
    from sqlalchemy.orm import joinedload

    query = task_service.db.query(TimeLogModel).options(
        joinedload(TimeLogModel.project),
        joinedload(TimeLogModel.task),
    )

    # Apply scope-based filtering
    query = task_service.rbac.filter_time_logs_by_scope(query)

    # Apply filters
    if period_from:
        query = query.filter(TimeLogModel.date >= period_from)

    if period_to:
        from datetime import timedelta
        end_date = period_to + timedelta(days=1)
        query = query.filter(TimeLogModel.date < end_date)

    if project_id:
        query = query.filter(TimeLogModel.project_id == project_id)

    timelogs = query.all()

    # Calculate summary
    total_hours = sum(tl.hours for tl in timelogs)

    # By project
    by_project = {}
    for tl in timelogs:
        pid = tl.project_id
        if pid not in by_project:
            by_project[pid] = {
                "project_id": pid,
                "project_name": tl.project.name if tl.project else "Unknown",
                "total_hours": Decimal("0"),
            }
        by_project[pid]["total_hours"] += tl.hours

    # By task
    by_task = {}
    for tl in timelogs:
        if tl.task_id:
            if tl.task_id not in by_task:
                by_task[tl.task_id] = {
                    "task_id": tl.task_id,
                    "task_title": tl.task.title if tl.task else "Unknown",
                    "total_hours": Decimal("0"),
                }
            by_task[tl.task_id]["total_hours"] += tl.hours

    # Daily totals
    daily_totals = {}
    for tl in timelogs:
        date_key = tl.date.date().isoformat()
        if date_key not in daily_totals:
            daily_totals[date_key] = Decimal("0")
        daily_totals[date_key] += tl.hours

    return {
        "total_hours": total_hours,
        "by_project": list(by_project.values()),
        "by_task": list(by_task.values()),
        "daily_totals": daily_totals,
        "period_from": period_from,
        "period_to": period_to,
    }
