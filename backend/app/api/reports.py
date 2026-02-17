"""
Weekly Reports API endpoints for TeamPanel.
Handles weekly report creation, submission, analytics, and export.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, RoleName
from app.models.report import ReportStatus
from app.services.report import (
    WeeklyReportService,
    ReportValidationError,
    ReportAccessError,
    ReportDeadlineError,
)
from app.schemas.report import (
    WeeklyReportCreate,
    WeeklyReportUpdate,
    WeeklyReportResponse,
    WeeklyReportListItem,
    WeeklyReportListResponse,
    ReportAnalyticsParams,
    ReportAnalyticsResponse,
    ReportExportParams,
    ReportExportResponse,
    ReportValidationResponse,
    ReportSubmitRequest,
    ReportLockRequest,
    ReportAuditResponse,
    ReportAuditEntry,
    PeriodType,
    ExportFormat,
)
from app.schemas.rbac import Scope
from app.api.deps import (
    CurrentUser,
    DBSession,
    require_permission,
    require_role,
)


router = APIRouter(prefix="/reports", tags=["Reports"])


def get_report_service(
    db: DBSession,
    current_user: CurrentUser
) -> WeeklyReportService:
    """Get weekly report service instance."""
    return WeeklyReportService(db, current_user)


def _build_report_response(report, service: WeeklyReportService) -> WeeklyReportResponse:
    """Build weekly report response."""
    # Calculate week dates
    week_start = report.week_start_date
    week_end = week_start.replace(day=week_start.day + 6) if week_start.day <= 24 else week_start

    # Calculate total hours
    total_hours = sum(
        entry.hours_int
        for line in report.lines
        for entry in line.entries
    )

    # Build lines response
    lines = []
    for line in report.lines:
        hours_data = {}
        for entry in line.entries:
            day_idx = entry.date.weekday()
            day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            day_name = day_names[day_idx]
            hours_data[day_name] = entry.hours_int

        # Fill missing days with 0
        for day in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
            if day not in hours_data:
                hours_data[day] = 0

        line_total = sum(hours_data.values())

        lines.append({
            "id": line.id,
            "project_id": line.project_id,
            "project_name": line.project.name if line.project else None,
            "project_code": line.project.code if line.project else None,
            "hours": hours_data,
            "total_hours": line_total,
        })

    # Calculate deadline
    from datetime import timedelta
    deadline = week_start + timedelta(days=7)
    deadline = datetime.combine(deadline, datetime.strptime("12:00", "%H:%M").time())

    # Calculate week string
    iso_cal = week_start.isocalendar()
    week_str = f"{iso_cal[0]}-W{iso_cal[1]:02d}"

    return WeeklyReportResponse(
        id=report.id,
        user_id=report.user_id,
        user_name=report.user.name if report.user else None,
        week=week_str,
        week_start_date=week_start,
        week_end_date=week_start + timedelta(days=6),
        status=report.status,
        lines=lines,
        total_hours=total_hours,
        can_edit=service.can_edit_report(report),
        can_submit=service.can_submit_report(report),
        deadline=deadline,
        is_locked=report.status in [ReportStatus.SUBMITTED, ReportStatus.APPROVED, ReportStatus.REJECTED],
        created_at=report.created_at,
        submitted_at=report.submitted_at,
    )


def _build_report_list_item(report) -> WeeklyReportListItem:
    """Build weekly report list item."""
    # Calculate total hours
    total_hours = sum(
        entry.hours_int
        for line in report.lines
        for entry in line.entries
    )

    # Calculate week string
    iso_cal = report.week_start_date.isocalendar()
    week_str = f"{iso_cal[0]}-W{iso_cal[1]:02d}"

    return WeeklyReportListItem(
        id=report.id,
        user_id=report.user_id,
        user_name=report.user.name if report.user else None,
        week=week_str,
        week_start_date=report.week_start_date,
        status=report.status,
        total_hours=total_hours,
        created_at=report.created_at,
        submitted_at=report.submitted_at,
    )


@router.get("/weekly", response_model=WeeklyReportListResponse)
async def list_weekly_reports(
    current_user: CurrentUser,
    db: DBSession,
    week: Optional[str] = Query(default=None, pattern=r'^\d{4}-W\d{2}$', description="Filter by week (YYYY-WNN)"),
    status_filter: Optional[ReportStatus] = Query(default=None, alias="status", description="Filter by status"),
    employee_id: Optional[int] = Query(default=None, gt=0, description="Filter by employee ID"),
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    skip: int = Query(default=0, ge=0, description="Pagination offset"),
    limit: int = Query(default=100, ge=1, le=500, description="Maximum records"),
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    List weekly reports with filters.

    **Query Parameters:**
    - `week`: Filter by week in ISO format (YYYY-WNN)
    - `status`: Filter by status (draft, submitted, approved, rejected, returned)
    - `employee_id`: Filter by employee/user ID
    - `project_id`: Filter by project ID
    - `skip`: Pagination offset
    - `limit`: Maximum records to return (max 500)

    **Scope-based filtering:**
    - Employees see only their own reports
    - PMs see reports in their projects
    - Admins/Finance/SuperAdmins see all reports

    **Permissions:** `reports:read`
    """
    reports, total = report_service.get_reports_list(
        week=week,
        status=status_filter,
        employee_id=employee_id,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )

    items = [_build_report_list_item(r) for r in reports]

    return WeeklyReportListResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/weekly/{report_id}", response_model=WeeklyReportResponse)
async def get_weekly_report(
    report_id: int,
    current_user: CurrentUser,
    db: DBSession,
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Get weekly report details by ID.

    **Path Parameters:**
    - `report_id`: Report ID

    **Response includes:**
    - All report details with lines and entries
    - Total hours calculation
    - Edit/submit permissions
    - Deadline information

    **Permissions:** `reports:read` + access check
    """
    try:
        report = report_service.get_weekly_report(report_id)
    except ReportAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    return _build_report_response(report, report_service)


@router.post("/weekly", response_model=WeeklyReportResponse, status_code=status.HTTP_201_CREATED)
async def create_weekly_report(
    data: WeeklyReportCreate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Create a new weekly report (draft).

    **Request Body:**
    - `week`: Week in ISO format (YYYY-WNN)
    - `lines`: List of project lines with hours
        - `project_id`: Project ID (must be accessible)
        - `hours`: Hours per day (Mon, Tue, Wed, Thu, Fri, Sat, Sun)

    **Validations:**
    - Project is required in each line
    - Cannot have duplicate projects
    - Hours must be non-negative integers
    - Daily hours limited by settings (default: 12)
    - Weekly hours limited by settings (default: 48)
    - User must have access to all projects

    **Permissions:** `reports:write`
    """
    try:
        report = report_service.create_weekly_report(data)
    except ReportValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except ReportAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    report = report_service._get_report_with_lines(report.id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report created but not found"
        )

    return _build_report_response(report, report_service)


@router.post("/weekly/{report_id}/submit", response_model=WeeklyReportResponse)
async def submit_weekly_report(
    report_id: int,
    data: ReportSubmitRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Submit a draft weekly report for approval.

    **Path Parameters:**
    - `report_id`: Report ID

    **Request Body:**
    - `confirm`: Confirmation that the report is accurate

    **Restrictions:**
    - Only report owner can submit
    - Report must be in draft status
    - Must be before deadline (Monday 12:00 after week end)
    - Must pass validation (hours limits)

    **Permissions:** `reports:write` + ownership check
    """
    try:
        report = report_service.submit_weekly_report(report_id)
    except ReportAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ReportValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except ReportDeadlineError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    report = report_service._get_report_with_lines(report.id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    return _build_report_response(report, report_service)


@router.patch("/weekly/{report_id}", response_model=WeeklyReportResponse)
async def update_weekly_report(
    report_id: int,
    data: WeeklyReportUpdate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Update a draft weekly report.

    **Path Parameters:**
    - `report_id`: Report ID

    **Request Body:**
    - `lines`: List of lines to update
        - `project_id`: Project ID
        - `hours`: New hours per day (optional)

    **Restrictions:**
    - Only report owner can update
    - Only draft reports can be edited
    - Must be before deadline
    - Same validations apply as for creation

    **Permissions:** `reports:write` + ownership check
    """
    try:
        report = report_service.update_weekly_report(report_id, data)
    except ReportAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ReportValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except ReportDeadlineError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Reload with relationships
    report = report_service._get_report_with_lines(report.id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    return _build_report_response(report, report_service)


@router.post("/weekly/{report_id}/lock", response_model=WeeklyReportResponse)
async def lock_weekly_report(
    report_id: int,
    data: ReportLockRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Lock a weekly report after deadline.

    **Path Parameters:**
    - `report_id`: Report ID

    **Request Body:**
    - `reason`: Optional reason for locking

    **Restrictions:**
    - Only Admin, Finance, PM, or SuperAdmin can lock
    - Report must not already be locked

    **Permissions:** Admin, Finance, PM, or SuperAdmin role
    """
    try:
        report = report_service.lock_weekly_report(report_id, data.reason)
    except ReportAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ReportValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Reload with relationships
    report = report_service._get_report_with_lines(report.id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    return _build_report_response(report, report_service)


@router.get("/analytics", response_model=ReportAnalyticsResponse)
async def get_analytics(
    current_user: CurrentUser,
    db: DBSession,
    period: PeriodType = Query(default=PeriodType.ALL, description="Period type (day, week, month, all)"),
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    employee_id: Optional[int] = Query(default=None, gt=0, description="Filter by employee ID"),
    team_id: Optional[int] = Query(default=None, gt=0, description="Filter by team ID"),
    date_from: Optional[date] = Query(default=None, description="Filter from date"),
    date_to: Optional[date] = Query(default=None, description="Filter to date"),
    include_costs: bool = Query(default=False, description="Include cost calculations (Finance/SuperAdmin only)"),
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Get weekly report analytics.

    **Query Parameters:**
    - `period`: Period type for breakdown (day, week, month, all)
    - `project_id`: Filter by project ID
    - `employee_id`: Filter by employee ID
    - `team_id`: Filter by team ID
    - `date_from`: Filter from date
    - `date_to`: Filter to date
    - `include_costs`: Include cost calculations (requires Finance/SuperAdmin)

    **Response includes:**
    - Total hours across all projects
    - Hours breakdown by project
    - Employee breakdown per project
    - Cost breakdown by project (if include_costs and permitted)
    - Time breakdown by period (day/week/month)

    **Cost calculation:**
    - hour_rate = salary_month / days_in_month / 8
    - project_cost = Σ (hour_rate × hours_on_project)

    **Permissions:** `reports:read` + scope filtering
    """
    params = ReportAnalyticsParams(
        period=period,
        project_id=project_id,
        employee_id=employee_id,
        team_id=team_id,
        date_from=date_from,
        date_to=date_to,
        include_costs=include_costs,
    )

    analytics = report_service.get_analytics(params)

    return ReportAnalyticsResponse(**analytics)


@router.get("/export")
async def export_reports(
    current_user: CurrentUser,
    db: DBSession,
    format: ExportFormat = Query(default=ExportFormat.CSV, description="Export format (csv, xlsx)"),
    week: Optional[str] = Query(default=None, pattern=r'^\d{4}-W\d{2}$', description="Specific week to export"),
    project_id: Optional[int] = Query(default=None, gt=0, description="Filter by project ID"),
    employee_id: Optional[int] = Query(default=None, gt=0, description="Filter by employee ID"),
    date_from: Optional[date] = Query(default=None, description="Filter from date"),
    date_to: Optional[date] = Query(default=None, description="Filter to date"),
    include_costs: bool = Query(default=False, description="Include cost columns (Finance/SuperAdmin only)"),
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Export weekly reports to CSV or XLSX format.

    **Query Parameters:**
    - `format`: Export format (csv, xlsx)
    - `week`: Specific week to export (YYYY-WNN)
    - `project_id`: Filter by project ID
    - `employee_id`: Filter by employee ID
    - `date_from`: Filter from date
    - `date_to`: Filter to date
    - `include_costs`: Include cost columns (requires Finance/SuperAdmin)

    **Export columns:**
    - Date
    - Employee
    - Project
    - Project Code
    - Hours
    - Hour Rate (if include_costs)
    - Cost (if include_costs)
    - Currency (if include_costs)

    **Permissions:** `reports:read` + scope filtering
    """
    params = ReportExportParams(
        format=format,
        week=week,
        project_id=project_id,
        employee_id=employee_id,
        date_from=date_from,
        date_to=date_to,
        include_costs=include_costs,
    )

    try:
        filename, content_type, data, record_count = report_service.export_reports(params)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Export failed: {str(e)}"
        )

    if format == ExportFormat.CSV:
        return JSONResponse(
            content={
                "format": format.value,
                "filename": filename,
                "content_type": content_type,
                "data": data,
                "record_count": record_count,
            }
        )
    else:
        return JSONResponse(
            content={
                "format": format.value,
                "filename": filename,
                "content_type": content_type,
                "data": data,
                "record_count": record_count,
            }
        )


@router.get("/weekly/{report_id}/audit", response_model=ReportAuditResponse)
async def get_report_audit_log(
    report_id: int,
    current_user: CurrentUser,
    db: DBSession,
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Get audit log for a weekly report.

    **Path Parameters:**
    - `report_id`: Report ID

    **Response includes:**
    - All actions performed on the report
    - Actor information
    - Timestamps
    - Action payloads

    **Permissions:** `reports:read` + access check
    """
    try:
        report = report_service.get_weekly_report(report_id)
    except ReportAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    audit_logs = report_service.get_report_audit_log(report_id)

    entries = [
        ReportAuditEntry(
            id=audit["id"],
            actor_id=audit["user_id"],
            actor_name=None,  # Would need to join with users table
            action=audit["action"],
            payload=audit.get("payload"),
            created_at=audit["created_at"],
        )
        for audit in audit_logs
    ]

    return ReportAuditResponse(
        report_id=report_id,
        entries=entries,
    )


@router.post("/weekly/{report_id}/validate", response_model=ReportValidationResponse)
async def validate_report(
    report_id: int,
    current_user: CurrentUser,
    db: DBSession,
    report_service: WeeklyReportService = Depends(get_report_service),
):
    """
    Validate a weekly report.

    **Path Parameters:**
    - `report_id`: Report ID

    **Validations:**
    - Project is required in each line
    - Hours are non-negative integers
    - Daily hours don't exceed limit
    - Weekly hours don't exceed limit
    - User has access to all projects

    **Permissions:** `reports:read` + access check
    """
    try:
        report = report_service.get_weekly_report(report_id)
    except ReportAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    # Build validation data
    from app.schemas.report import WeeklyReportLineCreate, HoursEntry

    lines_data = []
    for line in report.lines:
        hours_data = {}
        for entry in line.entries:
            day_idx = entry.date.weekday()
            day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            day_name = day_names[day_idx]
            hours_data[day_name] = entry.hours_int

        # Fill missing days
        for day in day_names:
            if day not in hours_data:
                hours_data[day] = 0

        lines_data.append(WeeklyReportLineCreate(
            project_id=line.project_id,
            hours=hours_data,
        ))

    # Validate
    settings = report_service._get_settings()
    is_valid, errors, warnings = report_service._validate_hours(lines_data, settings)

    # Calculate totals
    total_hours = sum(line.hours.total_hours for line in lines_data)
    max_daily = max(
        getattr(line.hours, day)
        for line in lines_data
        for day in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    ) if lines_data else 0
    max_weekly = total_hours

    return ReportValidationResponse(
        is_valid=is_valid,
        errors=errors,
        warnings=warnings,
        total_hours=total_hours,
        max_daily_hours=max_daily,
        max_weekly_hours=max_weekly,
    )
