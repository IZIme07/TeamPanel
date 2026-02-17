"""
Task and TimeLog schemas for TeamPanel.
Contains Pydantic models for task management and time tracking.
"""
from datetime import datetime, date
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator

from app.models.task import TaskStatus, TaskPriority


class TaskStatusDisplay(str, Enum):
    """Display names for task statuses."""
    BACKLOG = "Backlog"
    TODO = "To Do"
    IN_PROGRESS = "In Progress"
    IN_REVIEW = "In Review"
    DONE = "Done"
    BLOCKED = "Blocked"


class TaskCreate(BaseModel):
    """Schema for creating a new task."""
    project_id: int = Field(..., gt=0, description="Project ID")
    title: str = Field(..., min_length=1, max_length=255, description="Task title")
    description: Optional[str] = Field(default=None, max_length=10000, description="Task description")
    status: TaskStatus = Field(default=TaskStatus.TODO, description="Task status")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="Task priority")
    estimate_hours: Optional[float] = Field(default=None, ge=0, description="Estimated hours (>= 0)")
    assignee_id: Optional[int] = Field(default=None, gt=0, description="Assignee user ID")
    due_date: Optional[datetime] = Field(default=None, description="Due date")

    @field_validator('estimate_hours')
    @classmethod
    def validate_estimate_hours(cls, v: Optional[float]) -> Optional[float]:
        """Validate estimate hours is non-negative."""
        if v is not None and v < 0:
            raise ValueError('Estimate hours must be >= 0')
        return v

    @field_validator('due_date')
    @classmethod
    def validate_due_date_not_past(cls, v: Optional[datetime]) -> Optional[datetime]:
        """Warn if due date is in the past (allows but logs warning)."""
        if v and v < datetime.utcnow():
            # Note: In production, you might want to add this to a warnings list
            # For now, we allow it but the service layer will add a warning
            pass
        return v


class TaskUpdate(BaseModel):
    """Schema for updating a task."""
    title: Optional[str] = Field(default=None, min_length=1, max_length=255, description="Task title")
    description: Optional[str] = Field(default=None, max_length=10000, description="Task description")
    status: Optional[TaskStatus] = Field(default=None, description="Task status")
    priority: Optional[TaskPriority] = Field(default=None, description="Task priority")
    estimate_hours: Optional[float] = Field(default=None, ge=0, description="Estimated hours")
    assignee_id: Optional[int] = Field(default=None, gt=0, description="Assignee user ID")
    due_date: Optional[datetime] = Field(default=None, description="Due date")

    @field_validator('estimate_hours')
    @classmethod
    def validate_estimate_hours(cls, v: Optional[float]) -> Optional[float]:
        """Validate estimate hours is non-negative."""
        if v is not None and v < 0:
            raise ValueError('Estimate hours must be >= 0')
        return v


class TaskAssigneeInfo(BaseModel):
    """Assignee information for task response."""
    id: int
    name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class TaskProjectInfo(BaseModel):
    """Project information for task response."""
    id: int
    name: str
    code: str

    model_config = ConfigDict(from_attributes=True)


class TaskResponse(BaseModel):
    """Schema for task response with project and assignee details."""
    id: int = Field(..., description="Task ID")
    project_id: int = Field(..., description="Project ID")
    project_name: Optional[str] = Field(default=None, description="Project name")
    project_code: Optional[str] = Field(default=None, description="Project code")
    title: str = Field(..., description="Task title")
    description: Optional[str] = Field(default=None, description="Task description")
    status: TaskStatus = Field(..., description="Task status")
    status_display: str = Field(..., description="Human-readable status")
    priority: TaskPriority = Field(..., description="Task priority")
    estimate_hours: Optional[float] = Field(default=None, description="Estimated hours")
    actual_hours: Optional[float] = Field(default=None, description="Actual hours from timelogs")
    assignee_id: Optional[int] = Field(default=None, description="Assignee user ID")
    assignee_name: Optional[str] = Field(default=None, description="Assignee name")
    due_date: Optional[datetime] = Field(default=None, description="Due date")
    is_overdue: bool = Field(default=False, description="Whether task is overdue")
    hours_variance: Optional[float] = Field(default=None, description="estimate - actual (positive = under, negative = over)")
    created_at: datetime = Field(..., description="Created at")
    updated_at: datetime = Field(..., description="Updated at")
    completed_at: Optional[datetime] = Field(default=None, description="Completed at")

    model_config = ConfigDict(from_attributes=True)


class TaskListItem(BaseModel):
    """Schema for task list item."""
    id: int = Field(..., description="Task ID")
    project_id: int = Field(..., description="Project ID")
    project_name: Optional[str] = Field(default=None, description="Project name")
    project_code: Optional[str] = Field(default=None, description="Project code")
    title: str = Field(..., description="Task title")
    status: TaskStatus = Field(..., description="Task status")
    status_display: str = Field(..., description="Human-readable status")
    priority: TaskPriority = Field(..., description="Task priority")
    estimate_hours: Optional[float] = Field(default=None, description="Estimated hours")
    actual_hours: Optional[float] = Field(default=None, description="Actual hours")
    assignee_id: Optional[int] = Field(default=None, description="Assignee user ID")
    assignee_name: Optional[str] = Field(default=None, description="Assignee name")
    due_date: Optional[datetime] = Field(default=None, description="Due date")
    is_overdue: bool = Field(default=False, description="Whether task is overdue")
    created_at: datetime = Field(..., description="Created at")

    model_config = ConfigDict(from_attributes=True)


class TaskListParams(BaseModel):
    """Schema for task list query parameters."""
    project_id: Optional[int] = Field(default=None, gt=0, description="Filter by project ID")
    status: Optional[TaskStatus] = Field(default=None, description="Filter by status")
    priority: Optional[TaskPriority] = Field(default=None, description="Filter by priority")
    assignee_id: Optional[int] = Field(default=None, gt=0, description="Filter by assignee ID")
    due_date_from: Optional[date] = Field(default=None, description="Filter due dates from")
    due_date_to: Optional[date] = Field(default=None, description="Filter due dates to")
    created_from: Optional[datetime] = Field(default=None, description="Filter created from")
    created_to: Optional[datetime] = Field(default=None, description="Filter created to")
    skip: int = Field(default=0, ge=0, description="Pagination offset")
    limit: int = Field(default=100, ge=1, le=500, description="Maximum records")


class TaskListResponse(BaseModel):
    """Schema for task list response."""
    items: List[TaskListItem] = Field(default_factory=list, description="Task items")
    total: int = Field(..., description="Total number of items")
    skip: int = Field(..., description="Number of items skipped")
    limit: int = Field(..., description="Maximum items per page")


class TaskAssignRequest(BaseModel):
    """Schema for assigning a task."""
    assignee_id: int = Field(..., gt=0, description="User ID to assign")


class TaskStatusChangeRequest(BaseModel):
    """Schema for changing task status."""
    status: TaskStatus = Field(..., description="New status")
    comment: Optional[str] = Field(default=None, max_length=1000, description="Optional comment")


class TaskAnalyticsParams(BaseModel):
    """Schema for task analytics query parameters."""
    project_id: Optional[int] = Field(default=None, gt=0, description="Filter by project ID")
    status: Optional[TaskStatus] = Field(default=None, description="Filter by status")
    assignee_id: Optional[int] = Field(default=None, gt=0, description="Filter by assignee ID")
    date_from: Optional[date] = Field(default=None, description="Filter from date")
    date_to: Optional[date] = Field(default=None, description="Filter to date")
    include_timelogs: bool = Field(default=True, description="Include timelog-based analytics")


class TaskStatusCount(BaseModel):
    """Count of tasks by status."""
    status: TaskStatus = Field(..., description="Status")
    status_display: str = Field(..., description="Human-readable status")
    count: int = Field(..., description="Number of tasks")
    total_estimate_hours: Optional[float] = Field(default=None, description="Total estimated hours")
    total_actual_hours: Optional[float] = Field(default=None, description="Total actual hours")


class TaskPriorityCount(BaseModel):
    """Count of tasks by priority."""
    priority: TaskPriority = Field(..., description="Priority")
    count: int = Field(..., description="Number of tasks")


class ProjectTaskAnalytics(BaseModel):
    """Task analytics for a project."""
    project_id: int = Field(..., description="Project ID")
    project_name: str = Field(..., description="Project name")
    project_code: str = Field(..., description="Project code")
    total_tasks: int = Field(..., description="Total tasks")
    completed_tasks: int = Field(..., description="Completed tasks")
    in_progress_tasks: int = Field(..., description="In progress tasks")
    total_estimate_hours: Optional[float] = Field(default=None, description="Total estimated hours")
    total_actual_hours: Optional[float] = Field(default=None, description="Total actual hours")
    hours_variance: Optional[float] = Field(default=None, description="estimate - actual")
    is_over_budget: bool = Field(default=False, description="Whether actual > estimate")
    status_breakdown: List[TaskStatusCount] = Field(default_factory=list, description="Status breakdown")


class TaskEstimateVsActual(BaseModel):
    """Estimate vs actual hours comparison."""
    task_id: int = Field(..., description="Task ID")
    task_title: str = Field(..., description="Task title")
    estimate_hours: Optional[float] = Field(default=None, description="Estimated hours")
    actual_hours: float = Field(..., description="Actual hours")
    variance: float = Field(..., description="estimate - actual")
    is_over_budget: bool = Field(..., description="Whether actual > estimate")
    over_budget_percentage: Optional[float] = Field(default=None, description="Over budget percentage")


class TaskAnalyticsResponse(BaseModel):
    """Schema for task analytics response."""
    # Summary
    total_tasks: int = Field(..., description="Total tasks")
    completed_tasks: int = Field(..., description="Completed tasks")
    in_progress_tasks: int = Field(..., description="In progress tasks")
    total_estimate_hours: Optional[float] = Field(default=None, description="Total estimated hours")
    total_actual_hours: Optional[float] = Field(default=None, description="Total actual hours")
    overall_variance: Optional[float] = Field(default=None, description="Total estimate - actual")

    # Status breakdown
    status_breakdown: List[TaskStatusCount] = Field(default_factory=list, description="Tasks by status")

    # Priority breakdown
    priority_breakdown: List[TaskPriorityCount] = Field(default_factory=list, description="Tasks by priority")

    # Project breakdown
    projects: List[ProjectTaskAnalytics] = Field(default_factory=list, description="Analytics by project")

    # Over budget tasks
    over_budget_tasks: List[TaskEstimateVsActual] = Field(default_factory=list, description="Tasks where actual > estimate")

    # Under budget tasks
    under_budget_tasks: List[TaskEstimateVsActual] = Field(default_factory=list, description="Tasks where actual < estimate")

    # Metadata
    period_from: Optional[date] = Field(default=None, description="Filter from date")
    period_to: Optional[date] = Field(default=None, description="Filter to date")


# ==================== TimeLog Schemas ====================

class TimeLogCreate(BaseModel):
    """Schema for creating a time log entry."""
    task_id: Optional[int] = Field(default=None, gt=0, description="Task ID (optional)")
    project_id: int = Field(..., gt=0, description="Project ID")
    work_date: date = Field(..., description="Date of work")
    hours: float = Field(..., gt=0, le=24, description="Hours worked (0 < hours <= 24)")
    comment: Optional[str] = Field(default=None, max_length=2000, description="Comment about the work")

    @field_validator('work_date')
    @classmethod
    def validate_date_not_future(cls, v: date) -> date:
        """Validate date is not in the future."""
        if v > date.today():
            raise ValueError('Date cannot be in the future')
        return v


class TimeLogUpdate(BaseModel):
    """Schema for updating a time log entry."""
    task_id: Optional[int] = Field(default=None, gt=0, description="Task ID")
    work_date: Optional[date] = Field(default=None, description="Date of work")
    hours: Optional[float] = Field(default=None, gt=0, le=24, description="Hours worked")
    comment: Optional[str] = Field(default=None, max_length=2000, description="Comment")


class TimeLogTaskInfo(BaseModel):
    """Task information for timelog response."""
    id: int
    title: str

    model_config = ConfigDict(from_attributes=True)


class TimeLogUserInfo(BaseModel):
    """User information for timelog response."""
    id: int
    name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class TimeLogResponse(BaseModel):
    """Schema for time log response."""
    id: int = Field(..., description="TimeLog ID")
    user_id: int = Field(..., description="User ID")
    user_name: Optional[str] = Field(default=None, description="User name")
    task_id: Optional[int] = Field(default=None, description="Task ID")
    task_title: Optional[str] = Field(default=None, description="Task title")
    project_id: int = Field(..., description="Project ID")
    project_name: Optional[str] = Field(default=None, description="Project name")
    project_code: Optional[str] = Field(default=None, description="Project code")
    work_date: date = Field(..., description="Date of work")
    hours: float = Field(..., description="Hours worked")
    comment: Optional[str] = Field(default=None, description="Comment")
    created_at: datetime = Field(..., description="Created at")
    updated_at: datetime = Field(..., description="Updated at")

    model_config = ConfigDict(from_attributes=True)


class TimeLogListItem(BaseModel):
    """Schema for time log list item."""
    id: int = Field(..., description="TimeLog ID")
    user_id: int = Field(..., description="User ID")
    user_name: Optional[str] = Field(default=None, description="User name")
    task_id: Optional[int] = Field(default=None, description="Task ID")
    task_title: Optional[str] = Field(default=None, description="Task title")
    project_id: int = Field(..., description="Project ID")
    project_name: Optional[str] = Field(default=None, description="Project name")
    work_date: date = Field(..., description="Date of work")
    hours: float = Field(..., description="Hours worked")
    comment: Optional[str] = Field(default=None, description="Comment")
    created_at: datetime = Field(..., description="Created at")

    model_config = ConfigDict(from_attributes=True)


class TimeLogListParams(BaseModel):
    """Schema for time log list query parameters."""
    period_from: Optional[date] = Field(default=None, description="Filter from date")
    period_to: Optional[date] = Field(default=None, description="Filter to date")
    project_id: Optional[int] = Field(default=None, gt=0, description="Filter by project ID")
    employee_id: Optional[int] = Field(default=None, gt=0, description="Filter by employee/user ID")
    task_id: Optional[int] = Field(default=None, gt=0, description="Filter by task ID")
    week: Optional[str] = Field(default=None, pattern=r'^\d{4}-W\d{2}$', description="Filter by ISO week (YYYY-WNN)")
    skip: int = Field(default=0, ge=0, description="Pagination offset")
    limit: int = Field(default=100, ge=1, le=500, description="Maximum records")


class TimeLogListResponse(BaseModel):
    """Schema for time log list response."""
    items: List[TimeLogListItem] = Field(default_factory=list, description="TimeLog items")
    total: int = Field(..., description="Total number of items")
    skip: int = Field(..., description="Number of items skipped")
    limit: int = Field(..., description="Maximum items per page")


class TimeLogWeeklyEntry(BaseModel):
    """Time log entry for weekly pre-fill."""
    work_date: date = Field(..., description="Date")
    task_id: Optional[int] = Field(default=None, description="Task ID")
    task_title: Optional[str] = Field(default=None, description="Task title")
    hours: float = Field(..., description="Hours worked")
    comment: Optional[str] = Field(default=None, description="Comment")

    model_config = ConfigDict(from_attributes=True)


class TimeLogWeeklyPrefill(BaseModel):
    """Weekly time log pre-fill for report generation."""
    week: str = Field(..., description="Week in ISO format (YYYY-WNN)")
    week_start: date = Field(..., description="Week start date (Monday)")
    week_end: date = Field(..., description="Week end date (Sunday)")
    total_hours: float = Field(..., description="Total hours for the week")
    entries: List[TimeLogWeeklyEntry] = Field(default_factory=list, description="Daily entries")
    by_project: Dict[int, Dict[str, Any]] = Field(default_factory=dict, description="Hours by project")
    by_task: Dict[int, Dict[str, Any]] = Field(default_factory=dict, description="Hours by task")


class TimeLogDeleteResponse(BaseModel):
    """Response for time log deletion."""
    message: str = Field(..., description="Success message")
    time_log_id: int = Field(..., description="Deleted time log ID")
    deleted_hours: float = Field(..., description="Hours that were deleted")
