"""
Weekly Report schemas for TeamPanel.
Contains Pydantic models for weekly report creation, updates, analytics, and export.
"""
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator

from app.models.report import ReportStatus


class DayOfWeek(str, Enum):
    """Days of the week for time entry."""
    MON = "Mon"
    TUE = "Tue"
    WED = "Wed"
    THU = "Thu"
    FRI = "Fri"
    SAT = "Sat"
    SUN = "Sun"


class PeriodType(str, Enum):
    """Period types for analytics."""
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    ALL = "all"


class ExportFormat(str, Enum):
    """Export formats for reports."""
    CSV = "csv"
    XLSX = "xlsx"


class HoursEntry(BaseModel):
    """Hours entry for a single day."""
    Mon: int = Field(default=0, ge=0, description="Hours worked on Monday")
    Tue: int = Field(default=0, ge=0, description="Hours worked on Tuesday")
    Wed: int = Field(default=0, ge=0, description="Hours worked on Wednesday")
    Thu: int = Field(default=0, ge=0, description="Hours worked on Thursday")
    Fri: int = Field(default=0, ge=0, description="Hours worked on Friday")
    Sat: int = Field(default=0, ge=0, description="Hours worked on Saturday")
    Sun: int = Field(default=0, ge=0, description="Hours worked on Sunday")

    @property
    def total_hours(self) -> int:
        """Calculate total hours for the week."""
        return sum([self.Mon, self.Tue, self.Wed, self.Thu, self.Fri, self.Sat, self.Sun])


class WeeklyReportLineCreate(BaseModel):
    """Schema for creating a report line (project + hours)."""
    project_id: int = Field(..., gt=0, description="Project ID")
    hours: HoursEntry = Field(..., description="Hours worked per day")

    @field_validator('project_id')
    @classmethod
    def validate_project_id(cls, v: int) -> int:
        """Validate project ID is positive."""
        if v <= 0:
            raise ValueError('Project ID must be positive')
        return v


class WeeklyReportCreate(BaseModel):
    """Schema for creating a new weekly report."""
    week: str = Field(..., pattern=r'^\d{4}-W\d{2}$', description="Week in ISO format (YYYY-WNN)")
    lines: List[WeeklyReportLineCreate] = Field(
        ...,
        min_length=1,
        description="List of project lines with hours"
    )

    @field_validator('lines')
    @classmethod
    def validate_unique_projects(cls, v: List[WeeklyReportLineCreate]) -> List[WeeklyReportLineCreate]:
        """Validate that each project appears only once."""
        project_ids = [line.project_id for line in v]
        if len(project_ids) != len(set(project_ids)):
            raise ValueError('Each project can appear only once in the report')
        return v

    @field_validator('week')
    @classmethod
    def validate_week_format(cls, v: str) -> str:
        """Validate week format and ensure it's a valid week."""
        try:
            year, week = v.split('-W')
            week_num = int(week)
            if week_num < 1 or week_num > 53:
                raise ValueError('Week number must be between 01 and 53')
        except ValueError as e:
            if 'Week number' in str(e):
                raise
            raise ValueError('Week must be in format YYYY-WNN (e.g., 2024-W01)')
        return v


class WeeklyReportLineUpdate(BaseModel):
    """Schema for updating a report line."""
    project_id: Optional[int] = Field(default=None, gt=0, description="Project ID")
    hours: Optional[HoursEntry] = Field(default=None, description="Hours worked per day")


class WeeklyReportUpdate(BaseModel):
    """Schema for updating a weekly report."""
    lines: List[WeeklyReportLineUpdate] = Field(
        default_factory=list,
        description="List of project lines to update"
    )

    @field_validator('lines')
    @classmethod
    def validate_unique_projects(cls, v: List[WeeklyReportLineUpdate]) -> List[WeeklyReportLineUpdate]:
        """Validate that each project appears only once."""
        project_ids = [line.project_id for line in v if line.project_id is not None]
        if len(project_ids) != len(set(project_ids)):
            raise ValueError('Each project can appear only once in the report')
        return v


class WeeklyReportLineResponse(BaseModel):
    """Schema for a report line response."""
    id: int = Field(..., description="Line ID")
    project_id: int = Field(..., description="Project ID")
    project_name: Optional[str] = Field(default=None, description="Project name")
    project_code: Optional[str] = Field(default=None, description="Project code")
    hours: HoursEntry = Field(..., description="Hours worked per day")
    total_hours: int = Field(..., description="Total hours for this project")

    model_config = ConfigDict(from_attributes=True)


class WeeklyReportResponse(BaseModel):
    """Schema for weekly report response."""
    id: int = Field(..., description="Report ID")
    user_id: int = Field(..., description="User ID")
    user_name: Optional[str] = Field(default=None, description="User name")
    week: str = Field(..., description="Week in ISO format (YYYY-WNN)")
    week_start_date: date = Field(..., description="Week start date (Monday)")
    week_end_date: date = Field(..., description="Week end date (Sunday)")
    status: ReportStatus = Field(..., description="Report status")
    lines: List[WeeklyReportLineResponse] = Field(default_factory=list, description="Report lines")
    total_hours: int = Field(..., description="Total hours for the week")
    can_edit: bool = Field(default=False, description="Whether the report can be edited")
    can_submit: bool = Field(default=False, description="Whether the report can be submitted")
    deadline: Optional[datetime] = Field(default=None, description="Submission deadline")
    is_locked: bool = Field(default=False, description="Whether the report is locked")
    created_at: datetime = Field(..., description="Created at")
    submitted_at: Optional[datetime] = Field(default=None, description="Submitted at")

    model_config = ConfigDict(from_attributes=True)


class WeeklyReportListItem(BaseModel):
    """Schema for weekly report list item."""
    id: int = Field(..., description="Report ID")
    user_id: int = Field(..., description="User ID")
    user_name: Optional[str] = Field(default=None, description="User name")
    week: str = Field(..., description="Week in ISO format")
    week_start_date: date = Field(..., description="Week start date")
    status: ReportStatus = Field(..., description="Report status")
    total_hours: int = Field(..., description="Total hours")
    created_at: datetime = Field(..., description="Created at")
    submitted_at: Optional[datetime] = Field(default=None, description="Submitted at")

    model_config = ConfigDict(from_attributes=True)


class WeeklyReportListResponse(BaseModel):
    """Schema for weekly report list response."""
    items: List[WeeklyReportListItem] = Field(default_factory=list, description="Report items")
    total: int = Field(..., description="Total number of items")
    skip: int = Field(..., description="Number of items skipped")
    limit: int = Field(..., description="Maximum items per page")


class ReportAnalyticsParams(BaseModel):
    """Schema for analytics query parameters."""
    period: PeriodType = Field(default=PeriodType.ALL, description="Period type (day, week, month, all)")
    project_id: Optional[int] = Field(default=None, gt=0, description="Filter by project ID")
    employee_id: Optional[int] = Field(default=None, gt=0, description="Filter by employee/user ID")
    team_id: Optional[int] = Field(default=None, gt=0, description="Filter by team ID")
    date_from: Optional[date] = Field(default=None, description="Filter from date")
    date_to: Optional[date] = Field(default=None, description="Filter to date")
    include_costs: bool = Field(default=False, description="Include cost calculations (requires Finance/SuperAdmin)")


class ReportExportParams(BaseModel):
    """Schema for export query parameters."""
    format: ExportFormat = Field(default=ExportFormat.CSV, description="Export format (csv, xlsx)")
    week: Optional[str] = Field(default=None, pattern=r'^\d{4}-W\d{2}$', description="Specific week to export")
    project_id: Optional[int] = Field(default=None, gt=0, description="Filter by project ID")
    employee_id: Optional[int] = Field(default=None, gt=0, description="Filter by employee ID")
    date_from: Optional[date] = Field(default=None, description="Filter from date")
    date_to: Optional[date] = Field(default=None, description="Filter to date")
    include_costs: bool = Field(default=False, description="Include cost columns (requires Finance/SuperAdmin)")


class ProjectHoursAnalytics(BaseModel):
    """Analytics for hours by project."""
    project_id: int = Field(..., description="Project ID")
    project_name: str = Field(..., description="Project name")
    project_code: str = Field(..., description="Project code")
    total_hours: int = Field(..., description="Total hours")
    employees: List[Dict[str, Any]] = Field(default_factory=list, description="Breakdown by employee")


class ProjectCostAnalytics(BaseModel):
    """Analytics for costs by project."""
    project_id: int = Field(..., description="Project ID")
    project_name: str = Field(..., description="Project name")
    project_code: str = Field(..., description="Project code")
    total_cost: Decimal = Field(..., description="Total cost")
    currency: str = Field(..., description="Currency")
    employees: List[Dict[str, Any]] = Field(default_factory=list, description="Breakdown by employee")


class TimeBreakdownEntry(BaseModel):
    """Entry for time breakdown."""
    period: str = Field(..., description="Period identifier (date, week number, or month)")
    total_hours: int = Field(..., description="Total hours")
    start_date: date = Field(..., description="Period start date")
    end_date: date = Field(..., description="Period end date")


class ReportAnalyticsResponse(BaseModel):
    """Schema for analytics response."""
    # Summary
    total_hours: int = Field(..., description="Total hours across all projects")
    total_cost: Optional[Decimal] = Field(default=None, description="Total cost (if include_costs)")
    currency: Optional[str] = Field(default=None, description="Currency for costs")

    # Hours by project
    hours_by_project: List[ProjectHoursAnalytics] = Field(
        default_factory=list,
        description="Hours breakdown by project"
    )

    # Costs by project (if include_costs)
    costs_by_project: List[ProjectCostAnalytics] = Field(
        default_factory=list,
        description="Cost breakdown by project"
    )

    # Time breakdown
    breakdown: List[TimeBreakdownEntry] = Field(
        default_factory=list,
        description="Time breakdown by period (day/week/month)"
    )

    # Metadata
    period_type: PeriodType = Field(..., description="Period type used")
    date_from: Optional[date] = Field(default=None, description="Filter from date")
    date_to: Optional[date] = Field(default=None, description="Filter to date")


class ReportExportResponse(BaseModel):
    """Schema for export response."""
    format: ExportFormat = Field(..., description="Export format")
    filename: str = Field(..., description="Generated filename")
    content_type: str = Field(..., description="Content type")
    data: str = Field(..., description="Base64 encoded file content")
    record_count: int = Field(..., description="Number of records exported")


class ReportValidationResponse(BaseModel):
    """Schema for validation response."""
    is_valid: bool = Field(..., description="Whether the report is valid")
    errors: List[str] = Field(default_factory=list, description="List of validation errors")
    warnings: List[str] = Field(default_factory=list, description="List of warnings")
    total_hours: int = Field(..., description="Total hours")
    max_daily_hours: int = Field(..., description="Maximum hours in a single day")
    max_weekly_hours: int = Field(..., description="Maximum hours in the week")


class ReportSubmitRequest(BaseModel):
    """Schema for submitting a report."""
    confirm: bool = Field(default=True, description="Confirmation that the report is accurate")


class ReportLockRequest(BaseModel):
    """Schema for locking a report."""
    reason: Optional[str] = Field(default=None, max_length=500, description="Reason for locking")


class ReportAuditEntry(BaseModel):
    """Schema for a report audit log entry."""
    id: int = Field(..., description="Audit entry ID")
    actor_id: Optional[int] = Field(default=None, description="Actor user ID")
    actor_name: Optional[str] = Field(default=None, description="Actor name")
    action: str = Field(..., description="Action performed")
    payload: Optional[Dict[str, Any]] = Field(default=None, description="Action payload")
    created_at: datetime = Field(..., description="When action was performed")

    model_config = ConfigDict(from_attributes=True)


class ReportAuditResponse(BaseModel):
    """Schema for report audit log response."""
    report_id: int = Field(..., description="Report ID")
    entries: List[ReportAuditEntry] = Field(default_factory=list, description="Audit entries")
