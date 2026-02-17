"""
Weekly Report Service for TeamPanel.
Handles business logic for weekly report creation, submission, analytics, and export.
"""
import csv
import io
from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, or_, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.report import (
    WeeklyReport,
    WeeklyReportLine,
    WeeklyReportEntry,
    ReportStatus,
)
from app.models.user import User, RoleName
from app.models.project import Project
from app.models.salary import Salary, Settings
from app.schemas.report import (
    WeeklyReportCreate,
    WeeklyReportUpdate,
    WeeklyReportLineCreate,
    ReportAnalyticsParams,
    ReportExportParams,
    PeriodType,
    ExportFormat,
)
from app.services.rbac import RBACService
from app.services.audit import AuditService, AuditAction

if TYPE_CHECKING:
    from sqlalchemy.sql import Select


class ReportValidationError(Exception):
    """Exception raised for report validation errors."""
    pass


class ReportAccessError(Exception):
    """Exception raised for report access errors."""
    pass


class ReportDeadlineError(Exception):
    """Exception raised when deadline has passed."""
    pass


class WeeklyReportService:
    """
    Service for handling weekly report operations.

    Implements:
    - Report creation and submission
    - Deadline enforcement (Sunday end of day or Monday 12:00)
    - Locking after deadline
    - Analytics with cost calculations
    - CSV/XLSX export
    - Comprehensive validation
    - Audit logging
    """

    # Day names mapping
    DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user
        self.rbac = RBACService(db, user)
        self.audit_service = AuditService(db)

    # ==================== Helper Methods ====================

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
            # ISO week 1 is the week containing the first Thursday of the year
            jan_4 = date(int(year), 1, 4)
            # Find the Monday of week 1
            week_1_monday = jan_4 - timedelta(days=jan_4.weekday())
            # Calculate the Monday of the requested week
            week_start = week_1_monday + timedelta(weeks=week_num - 1)
            week_end = week_start + timedelta(days=6)
            return week_start, week_end
        except Exception as e:
            raise ReportValidationError(f"Invalid week format: {week_str}") from e

    def _get_current_week(self) -> str:
        """Get current week in ISO format."""
        today = date.today()
        iso_cal = today.isocalendar()
        return f"{iso_cal[0]}-W{iso_cal[1]:02d}"

    def _get_deadline(self, week_start: date) -> datetime:
        """
        Get submission deadline for a report.

        Default: End of Sunday (23:59:59) or Monday 12:00
        Using Monday 12:00 as the deadline.
        """
        week_end = week_start + timedelta(days=6)  # Sunday
        monday = week_end + timedelta(days=1)
        return datetime.combine(monday, datetime.strptime("12:00", "%H:%M").time())

    def _is_past_deadline(self, week_start: date) -> bool:
        """Check if the deadline has passed for a given week."""
        deadline = self._get_deadline(week_start)
        return datetime.utcnow() > deadline

    def _get_settings(self) -> Settings:
        """Get system settings."""
        settings = self.db.query(Settings).first()
        if not settings:
            # Create default settings if not exist
            settings = Settings(
                rate_mode="hourly",
                hours_per_day=8,
                day_limit=12,
                week_limit=48,
                default_currency="USD",
                overtime_allowed=False,
                overtime_multiplier=Decimal("1.5"),
            )
            self.db.add(settings)
            self.db.commit()
            self.db.refresh(settings)
        return settings

    def _get_salary_for_user(self, user_id: int, ref_date: date) -> Optional[Salary]:
        """Get active salary for a user at a given date."""
        salary = self.db.query(Salary).filter(
            Salary.user_id == user_id,
            Salary.is_active == True,
            Salary.effective_from <= ref_date,
            or_(
                Salary.effective_to.is_(None),
                Salary.effective_to >= ref_date
            )
        ).order_by(Salary.effective_from.desc()).first()
        return salary

    def _calculate_hour_rate(self, salary: Salary, ref_date: date) -> Decimal:
        """
        Calculate hourly rate from monthly salary.

        Formula: hour_rate = salary_month / days_in_month / 8
        """
        settings = self._get_settings()

        # Get days in the month
        year = ref_date.year
        month = ref_date.month

        # Calculate days in month
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        days_in_month = (next_month - date(year, month, 1)).days

        # Use calendar days or work days based on settings
        if settings.rate_mode == "daily":
            work_days = settings.hours_per_day
        else:
            work_days = days_in_month

        # Calculate hourly rate
        hour_rate = salary.amount / Decimal(str(work_days)) / Decimal("8")
        return hour_rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    def _get_days_in_month(self, ref_date: date) -> int:
        """Get number of days in the month."""
        year = ref_date.year
        month = ref_date.month
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        return (next_month - date(year, month, 1)).days

    def _create_audit_log(
        self,
        report_id: int,
        action: str,
        payload: Optional[Dict[str, Any]] = None
    ) -> None:
        """Create an audit log entry."""
        self.audit_service.log(
            action=action,
            user=self.user,
            resource_type="report",
            resource_id=report_id,
            payload=payload,
        )

    # ==================== Validation Methods ====================

    def _validate_hours(
        self,
        lines: List[WeeklyReportLineCreate],
        settings: Settings
    ) -> Tuple[bool, List[str], List[str]]:
        """
        Validate hours in report lines.

        Checks:
        - Each project is required
        - Hours are non-negative integers
        - Daily hours don't exceed day_limit
        - Weekly hours don't exceed week_limit

        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        errors = []
        warnings = []

        # Check for empty projects
        for i, line in enumerate(lines):
            if not line.project_id:
                errors.append(f"Line {i + 1}: Project is required")

        # Check daily and weekly limits
        day_totals = {day: 0 for day in self.DAY_NAMES}
        week_total = 0

        for line in lines:
            hours = line.hours
            line_total = hours.total_hours
            week_total += line_total

            for day in self.DAY_NAMES:
                day_hours = getattr(hours, day)
                day_totals[day] += day_hours

                # Check daily limit
                if day_hours > settings.day_limit:
                    errors.append(
                        f"Day {day}: {day_hours} hours exceeds daily limit of {settings.day_limit}"
                    )
                elif day_hours > settings.hours_per_day:
                    warnings.append(
                        f"Day {day}: {day_hours} hours exceeds standard {settings.hours_per_day} hours"
                    )

        # Check weekly limit
        if week_total > settings.week_limit:
            errors.append(
                f"Weekly total {week_total} hours exceeds limit of {settings.week_limit}"
            )

        is_valid = len(errors) == 0
        return is_valid, errors, warnings

    def validate_report(self, data: WeeklyReportCreate) -> Tuple[bool, List[str], List[str]]:
        """
        Validate a report before creation/submission.

        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        errors = []
        warnings = []

        # Check week format
        try:
            week_start, week_end = self._get_week_dates(data.week)
        except ReportValidationError as e:
            errors.append(str(e))
            return False, errors, warnings

        # Check if week is in the future
        if week_start > date.today():
            warnings.append(f"Week {data.week} starts in the future")

        # Validate hours
        settings = self._get_settings()
        is_valid, hour_errors, hour_warnings = self._validate_hours(data.lines, settings)
        errors.extend(hour_errors)
        warnings.extend(hour_warnings)

        # Check project access
        for line in data.lines:
            if not self.rbac.can_access_project(line.project_id):
                errors.append(f"No access to project {line.project_id}")

        return len(errors) == 0, errors, warnings

    # ==================== CRUD Operations ====================

    def create_weekly_report(self, data: WeeklyReportCreate) -> WeeklyReport:
        """
        Create a new weekly report (draft).

        Args:
            data: WeeklyReportCreate schema with report details

        Returns:
            Created WeeklyReport object

        Raises:
            ReportValidationError: If validation fails
            ReportAccessError: If user doesn't have access to projects
        """
        # Validate
        is_valid, errors, warnings = self.validate_report(data)
        if not is_valid:
            raise ReportValidationError("; ".join(errors))

        # Get week dates
        week_start, week_end = self._get_week_dates(data.week)

        # Check if report already exists for this week
        existing = self.db.query(WeeklyReport).filter(
            WeeklyReport.user_id == self.user.id,
            WeeklyReport.week_start_date == week_start
        ).first()

        if existing:
            raise ReportValidationError(
                f"Report for week {data.week} already exists (ID: {existing.id})"
            )

        # Create report
        report = WeeklyReport(
            user_id=self.user.id,
            week_start_date=week_start,
            status=ReportStatus.DRAFT,
            created_at=datetime.utcnow(),
        )
        self.db.add(report)
        self.db.flush()  # Get report ID

        # Create lines and entries
        for line_data in data.lines:
            # Verify project exists
            project = self.db.query(Project).filter(
                Project.id == line_data.project_id
            ).first()
            if not project:
                raise ReportValidationError(f"Project {line_data.project_id} not found")
            if not project.is_active:
                raise ReportValidationError(f"Project '{project.name}' is not active")

            # Create line
            line = WeeklyReportLine(
                report_id=report.id,
                project_id=line_data.project_id,
            )
            self.db.add(line)
            self.db.flush()

            # Create entries for each day
            current_date = week_start
            for day_name in self.DAY_NAMES:
                hours = getattr(line_data.hours, day_name)
                if hours > 0:
                    entry = WeeklyReportEntry(
                        line_id=line.id,
                        date=current_date,
                        hours_int=hours,
                    )
                    self.db.add(entry)
                current_date += timedelta(days=1)

        self.db.commit()
        self.db.refresh(report)

        # Audit log
        self._create_audit_log(
            report.id,
            AuditAction.REPORT_CREATE,
            {
                "action": "create_draft",
                "week": data.week,
                "lines_count": len(data.lines),
            }
        )

        return report

    def submit_weekly_report(self, report_id: int) -> WeeklyReport:
        """
        Submit a draft report for approval.

        Args:
            report_id: ID of report to submit

        Returns:
            Updated WeeklyReport object

        Raises:
            ReportAccessError: If user doesn't have access
            ReportValidationError: If report is invalid or deadline passed
        """
        report = self._get_report_with_lines(report_id)
        if not report:
            raise ReportAccessError("Report not found")

        # Check ownership
        if report.user_id != self.user.id:
            raise ReportAccessError("Only the report owner can submit")

        # Check status
        if report.status != ReportStatus.DRAFT:
            raise ReportValidationError(
                f"Cannot submit report in status: {report.status.value}"
            )

        # Check deadline
        if self._is_past_deadline(report.week_start_date):
            raise ReportDeadlineError(
                "Submission deadline has passed. Report cannot be submitted."
            )

        # Validate report
        lines_data = []
        for line in report.lines:
            hours_data = {}
            for entry in line.entries:
                day_name = self.DAY_NAMES[entry.date.weekday()]
                hours_data[day_name] = entry.hours_int
            # Fill missing days with 0
            for day in self.DAY_NAMES:
                if day not in hours_data:
                    hours_data[day] = 0

            lines_data.append(WeeklyReportLineCreate(
                project_id=line.project_id,
                hours=hours_data,
            ))

        settings = self._get_settings()
        is_valid, errors, _ = self._validate_hours(lines_data, settings)
        if not is_valid:
            raise ReportValidationError("; ".join(errors))

        # Update status
        report.status = ReportStatus.SUBMITTED
        report.submitted_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(report)

        # Audit log
        self._create_audit_log(
            report.id,
            AuditAction.REPORT_SUBMIT,
            {"action": "submit_for_approval"}
        )

        return report

    def update_weekly_report(
        self,
        report_id: int,
        data: WeeklyReportUpdate
    ) -> WeeklyReport:
        """
        Update a draft report.

        Only allowed for draft reports before deadline.

        Args:
            report_id: ID of report to update
            data: WeeklyReportUpdate schema with changes

        Returns:
            Updated WeeklyReport object

        Raises:
            ReportAccessError: If user doesn't have access
            ReportValidationError: If validation fails or deadline passed
        """
        report = self._get_report_with_lines(report_id)
        if not report:
            raise ReportAccessError("Report not found")

        # Check ownership
        if report.user_id != self.user.id:
            raise ReportAccessError("Only the report owner can update")

        # Check status
        if report.status != ReportStatus.DRAFT:
            raise ReportValidationError(
                f"Cannot update report in status: {report.status.value}. "
                "Only draft reports can be edited."
            )

        # Check deadline
        if self._is_past_deadline(report.week_start_date):
            raise ReportDeadlineError(
                "Editing deadline has passed. Report is locked."
            )

        # Build current hours data
        current_hours = {}
        for line in report.lines:
            hours_data = {}
            for entry in line.entries:
                day_name = self.DAY_NAMES[entry.date.weekday()]
                hours_data[day_name] = entry.hours_int
            for day in self.DAY_NAMES:
                if day not in hours_data:
                    hours_data[day] = 0
            current_hours[line.project_id] = hours_data

        # Apply updates
        changes = []
        for line_update in data.lines:
            if line_update.project_id is None:
                continue

            project_id = line_update.project_id

            # Find existing line or create new one
            existing_line = next(
                (l for l in report.lines if l.project_id == project_id),
                None
            )

            if line_update.hours:
                if existing_line:
                    # Update existing line entries
                    for entry in existing_line.entries:
                        day_name = self.DAY_NAMES[entry.date.weekday()]
                        new_hours = getattr(line_update.hours, day_name)
                        if new_hours != entry.hours_int:
                            changes.append({
                                "project_id": project_id,
                                "day": day_name,
                                "old": entry.hours_int,
                                "new": new_hours,
                            })
                            entry.hours_int = new_hours
                else:
                    # Create new line
                    new_line = WeeklyReportLine(
                        report_id=report.id,
                        project_id=project_id,
                    )
                    self.db.add(new_line)
                    self.db.flush()

                    current_date = report.week_start_date
                    for day_name in self.DAY_NAMES:
                        hours = getattr(line_update.hours, day_name)
                        if hours > 0:
                            entry = WeeklyReportEntry(
                                line_id=new_line.id,
                                date=current_date,
                                hours_int=hours,
                            )
                            self.db.add(entry)
                        current_date += timedelta(days=1)

                    changes.append({
                        "project_id": project_id,
                        "action": "added",
                    })

        # Validate updated report
        lines_data = []
        for line in report.lines:
            hours_data = {}
            for entry in line.entries:
                day_name = self.DAY_NAMES[entry.date.weekday()]
                hours_data[day_name] = entry.hours_int
            for day in self.DAY_NAMES:
                if day not in hours_data:
                    hours_data[day] = 0
            lines_data.append(WeeklyReportLineCreate(
                project_id=line.project_id,
                hours=hours_data,
            ))

        settings = self._get_settings()
        is_valid, errors, _ = self._validate_hours(lines_data, settings)
        if not is_valid:
            raise ReportValidationError("; ".join(errors))

        self.db.commit()
        self.db.refresh(report)

        # Audit log
        if changes:
            self._create_audit_log(
                report.id,
                AuditAction.REPORT_UPDATE,
                {"action": "update", "changes": changes}
            )

        return report

    def lock_weekly_report(self, report_id: int, reason: Optional[str] = None) -> WeeklyReport:
        """
        Lock a report after deadline.

        Only Admin, Finance, PM, or SuperAdmin can lock reports.

        Args:
            report_id: ID of report to lock
            reason: Optional reason for locking

        Returns:
            Updated WeeklyReport object

        Raises:
            ReportAccessError: If user doesn't have permission
        """
        # Check permission
        if not self.rbac.has_any_role([
            RoleName.ADMIN,
            RoleName.FINANCE,
            RoleName.PM,
            RoleName.SUPER_ADMIN,
        ]):
            raise ReportAccessError("Only Admin, Finance, PM, or SuperAdmin can lock reports")

        report = self._get_report_with_lines(report_id)
        if not report:
            raise ReportAccessError("Report not found")

        # Check if already locked (submitted or approved)
        if report.status in [ReportStatus.SUBMITTED, ReportStatus.APPROVED, ReportStatus.REJECTED]:
            raise ReportValidationError(f"Report is already in status: {report.status.value}")

        # Lock the report
        report.status = ReportStatus.SUBMITTED  # Mark as submitted/locked
        report.submitted_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(report)

        # Audit log
        self._create_audit_log(
            report.id,
            "report.lock",
            {"action": "lock", "reason": reason}
        )

        return report

    def get_weekly_report(self, report_id: int) -> WeeklyReport:
        """
        Get a weekly report by ID.

        Args:
            report_id: ID of report to get

        Returns:
            WeeklyReport object

        Raises:
            ReportAccessError: If user doesn't have access
        """
        report = self._get_report_with_lines(report_id)
        if not report:
            raise ReportAccessError("Report not found")

        # Check access
        if not self.rbac.can_access_report(report_id):
            raise ReportAccessError("Access denied")

        return report

    def get_reports_list(
        self,
        week: Optional[str] = None,
        status: Optional[ReportStatus] = None,
        employee_id: Optional[int] = None,
        project_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[WeeklyReport], int]:
        """
        Get list of weekly reports with filters.

        Args:
            week: Filter by week (YYYY-WNN format)
            status: Filter by status
            employee_id: Filter by employee/user ID
            project_id: Filter by project ID
            skip: Pagination offset
            limit: Maximum records to return

        Returns:
            Tuple of (reports list, total count)
        """
        query = self.db.query(WeeklyReport).options(
            joinedload(WeeklyReport.user),
            joinedload(WeeklyReport.lines).joinedload(WeeklyReportLine.project),
        )

        # Apply scope-based filtering
        query = self.rbac.filter_reports_by_scope(query)

        # Apply filters
        if week:
            week_start, _ = self._get_week_dates(week)
            query = query.filter(WeeklyReport.week_start_date == week_start)

        if status:
            query = query.filter(WeeklyReport.status == status)

        if employee_id:
            query = query.filter(WeeklyReport.user_id == employee_id)

        if project_id:
            query = query.join(WeeklyReportLine).filter(
                WeeklyReportLine.project_id == project_id
            )

        # Get total count
        total = query.count()

        # Apply pagination
        reports = query.offset(skip).limit(limit).all()

        return reports, total

    def _get_report_with_lines(self, report_id: int) -> Optional[WeeklyReport]:
        """Get report with all lines and entries loaded."""
        return self.db.query(WeeklyReport).options(
            joinedload(WeeklyReport.user),
            joinedload(WeeklyReport.lines).joinedload(WeeklyReportLine.project),
            joinedload(WeeklyReport.lines).joinedload(WeeklyReportLine.entries),
        ).filter(WeeklyReport.id == report_id).first()

    # ==================== Analytics Methods ====================

    def get_analytics(self, params: ReportAnalyticsParams) -> Dict[str, Any]:
        """
        Get report analytics.

        Args:
            params: ReportAnalyticsParams with filters

        Returns:
            Dictionary with analytics data
        """
        # Build base query
        query = self.db.query(
            WeeklyReport,
            WeeklyReportLine,
            WeeklyReportEntry,
            Project,
            User,
        ).join(
            WeeklyReportLine, WeeklyReport.id == WeeklyReportLine.report_id
        ).join(
            WeeklyReportEntry, WeeklyReportLine.id == WeeklyReportEntry.line_id
        ).join(
            Project, WeeklyReportLine.project_id == Project.id
        ).join(
            User, WeeklyReport.user_id == User.id
        ).filter(
            WeeklyReport.status.in_([ReportStatus.SUBMITTED, ReportStatus.APPROVED])
        )

        # Apply filters
        if params.project_id:
            query = query.filter(WeeklyReportLine.project_id == params.project_id)

        if params.employee_id:
            query = query.filter(WeeklyReport.user_id == params.employee_id)

        if params.team_id:
            query = query.filter(User.team_id == params.team_id)

        if params.date_from:
            query = query.filter(WeeklyReportEntry.date >= params.date_from)

        if params.date_to:
            query = query.filter(WeeklyReportEntry.date <= params.date_to)

        results = query.all()

        if not results:
            return self._empty_analytics_response(params)

        # Aggregate data
        project_hours: Dict[int, Dict[str, Any]] = {}
        time_by_period: Dict[str, Dict[str, Any]] = {}

        for report, line, entry, project, user in results:
            # Project hours
            if line.project_id not in project_hours:
                project_hours[line.project_id] = {
                    "project_id": project.id,
                    "project_name": project.name,
                    "project_code": project.code,
                    "total_hours": 0,
                    "employees": {},
                }

            project_hours[line.project_id]["total_hours"] += entry.hours_int

            # Employee breakdown
            if user.id not in project_hours[line.project_id]["employees"]:
                project_hours[line.project_id]["employees"][user.id] = {
                    "user_id": user.id,
                    "user_name": user.name,
                    "total_hours": 0,
                }
            project_hours[line.project_id]["employees"][user.id]["total_hours"] += entry.hours_int

            # Time breakdown by period
            period_key = self._get_period_key(entry.date, params.period)
            if period_key not in time_by_period:
                period_dates = self._get_period_dates(entry.date, params.period)
                time_by_period[period_key] = {
                    "period": period_key,
                    "total_hours": 0,
                    "start_date": period_dates[0],
                    "end_date": period_dates[1],
                }
            time_by_period[period_key]["total_hours"] += entry.hours_int

        # Calculate costs if requested and permitted
        costs_by_project = []
        total_cost = None
        currency = None

        if params.include_costs and self.rbac.has_any_role([
            RoleName.FINANCE,
            RoleName.SUPER_ADMIN,
        ]):
            costs_by_project, total_cost, currency = self._calculate_project_costs(
                project_hours,
                params.date_from,
                params.date_to,
            )

        # Build response
        hours_by_project = [
            {
                "project_id": p["project_id"],
                "project_name": p["project_name"],
                "project_code": p["project_code"],
                "total_hours": p["total_hours"],
                "employees": list(p["employees"].values()),
            }
            for p in project_hours.values()
        ]

        breakdown = [
            {
                "period": b["period"],
                "total_hours": b["total_hours"],
                "start_date": b["start_date"],
                "end_date": b["end_date"],
            }
            for b in sorted(time_by_period.values(), key=lambda x: x["start_date"])
        ]

        total_hours = sum(p["total_hours"] for p in project_hours.values())

        return {
            "total_hours": total_hours,
            "total_cost": total_cost,
            "currency": currency,
            "hours_by_project": hours_by_project,
            "costs_by_project": costs_by_project,
            "breakdown": breakdown,
            "period_type": params.period,
            "date_from": params.date_from,
            "date_to": params.date_to,
        }

    def _get_period_key(self, dt: date, period_type: PeriodType) -> str:
        """Get period key for grouping."""
        if period_type == PeriodType.DAY:
            return dt.isoformat()
        elif period_type == PeriodType.WEEK:
            iso_cal = dt.isocalendar()
            return f"{iso_cal[0]}-W{iso_cal[1]:02d}"
        elif period_type == PeriodType.MONTH:
            return f"{dt.year}-{dt.month:02d}"
        else:  # ALL
            return "all"

    def _get_period_dates(self, dt: date, period_type: PeriodType) -> Tuple[date, date]:
        """Get start and end dates for a period."""
        if period_type == PeriodType.DAY:
            return dt, dt
        elif period_type == PeriodType.WEEK:
            # Monday to Sunday
            return dt - timedelta(days=dt.weekday()), dt - timedelta(days=dt.weekday()) + timedelta(days=6)
        elif period_type == PeriodType.MONTH:
            # First to last day of month
            start = date(dt.year, dt.month, 1)
            if dt.month == 12:
                end = date(dt.year + 1, 1, 1) - timedelta(days=1)
            else:
                end = date(dt.year, dt.month + 1, 1) - timedelta(days=1)
            return start, end
        else:  # ALL
            return date(2000, 1, 1), date(2100, 12, 31)

    def _calculate_project_costs(
        self,
        project_hours: Dict[int, Dict[str, Any]],
        date_from: Optional[date],
        date_to: Optional[date],
    ) -> Tuple[List[Dict[str, Any]], Optional[Decimal], Optional[str]]:
        """
        Calculate costs for projects based on employee salaries.

        Returns:
            Tuple of (costs_by_project, total_cost, currency)
        """
        settings = self._get_settings()
        currency = settings.default_currency
        total_cost = Decimal("0")
        costs_by_project = []

        for proj_id, proj_data in project_hours.items():
            proj_total_cost = Decimal("0")
            employee_costs = []

            for emp_data in proj_data["employees"].values():
                user_id = emp_data["user_id"]
                hours = emp_data["total_hours"]

                # Get salary for employee
                ref_date = date_from or date.today()
                salary = self._get_salary_for_user(user_id, ref_date)

                if salary:
                    hour_rate = self._calculate_hour_rate(salary, ref_date)
                    cost = hour_rate * Decimal(str(hours))
                    proj_total_cost += cost

                    employee_costs.append({
                        "user_id": user_id,
                        "user_name": emp_data["user_name"],
                        "hours": hours,
                        "hour_rate": float(hour_rate),
                        "cost": float(cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
                    })
                else:
                    employee_costs.append({
                        "user_id": user_id,
                        "user_name": emp_data["user_name"],
                        "hours": hours,
                        "hour_rate": 0,
                        "cost": 0,
                        "note": "No salary record",
                    })

            proj_total_cost = proj_total_cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            total_cost += proj_total_cost

            costs_by_project.append({
                "project_id": proj_data["project_id"],
                "project_name": proj_data["project_name"],
                "project_code": proj_data["project_code"],
                "total_cost": float(proj_total_cost),
                "currency": currency,
                "employees": employee_costs,
            })

        return costs_by_project, total_cost, currency

    def _empty_analytics_response(self, params: ReportAnalyticsParams) -> Dict[str, Any]:
        """Return empty analytics response."""
        return {
            "total_hours": 0,
            "total_cost": None,
            "currency": None,
            "hours_by_project": [],
            "costs_by_project": [],
            "breakdown": [],
            "period_type": params.period,
            "date_from": params.date_from,
            "date_to": params.date_to,
        }

    # ==================== Export Methods ====================

    def export_reports(self, params: ReportExportParams) -> Tuple[str, str, str, int]:
        """
        Export reports to CSV or XLSX format.

        Args:
            params: ReportExportParams with filters and format

        Returns:
            Tuple of (filename, content_type, data, record_count)
        """
        # Get reports with filters
        query = self.db.query(
            WeeklyReport,
            WeeklyReportLine,
            WeeklyReportEntry,
            Project,
            User,
        ).join(
            WeeklyReportLine, WeeklyReport.id == WeeklyReportLine.report_id
        ).join(
            WeeklyReportEntry, WeeklyReportLine.id == WeeklyReportEntry.line_id
        ).join(
            Project, WeeklyReportLine.project_id == Project.id
        ).join(
            User, WeeklyReport.user_id == User.id
        ).filter(
            WeeklyReport.status.in_([ReportStatus.SUBMITTED, ReportStatus.APPROVED])
        ).order_by(
            WeeklyReportEntry.date,
            User.name,
            Project.name,
        )

        # Apply filters
        if params.week:
            week_start, _ = self._get_week_dates(params.week)
            query = query.filter(WeeklyReport.week_start_date == week_start)

        if params.project_id:
            query = query.filter(WeeklyReportLine.project_id == params.project_id)

        if params.employee_id:
            query = query.filter(WeeklyReport.user_id == params.employee_id)

        if params.date_from:
            query = query.filter(WeeklyReportEntry.date >= params.date_from)

        if params.date_to:
            query = query.filter(WeeklyReportEntry.date <= params.date_to)

        results = query.all()

        # Prepare data
        rows = []
        headers = [
            "Date",
            "Employee",
            "Project",
            "Project Code",
            "Hours",
        ]

        if params.include_costs and self.rbac.has_any_role([
            RoleName.FINANCE,
            RoleName.SUPER_ADMIN,
        ]):
            headers.extend(["Hour Rate", "Cost", "Currency"])

        for report, line, entry, project, user in results:
            row = [
                entry.date.isoformat(),
                user.name,
                project.name,
                project.code,
                entry.hours_int,
            ]

            if params.include_costs and self.rbac.has_any_role([
                RoleName.FINANCE,
                RoleName.SUPER_ADMIN,
            ]):
                ref_date = entry.date
                salary = self._get_salary_for_user(user.id, ref_date)
                if salary:
                    hour_rate = self._calculate_hour_rate(salary, ref_date)
                    cost = hour_rate * Decimal(str(entry.hours_int))
                    row.extend([
                        float(hour_rate),
                        float(cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
                        salary.currency,
                    ])
                else:
                    row.extend([0, 0, "N/A"])

            rows.append(row)

        # Generate export
        if params.format == ExportFormat.CSV:
            return self._export_csv(headers, rows)
        else:
            return self._export_xlsx(headers, rows)

    def _export_csv(
        self,
        headers: List[str],
        rows: List[List[Any]]
    ) -> Tuple[str, str, str, int]:
        """Export data to CSV format."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(rows)

        content = output.getvalue()
        output.close()

        filename = f"weekly_reports_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

        return filename, "text/csv", content, len(rows)

    def _export_xlsx(
        self,
        headers: List[str],
        rows: List[List[Any]]
    ) -> Tuple[str, str, str, int]:
        """Export data to XLSX format."""
        try:
            import openpyxl
            from openpyxl import Workbook
        except ImportError:
            # Fallback to CSV if openpyxl not installed
            return self._export_csv(headers, rows)

        wb = Workbook()
        ws = wb.active
        ws.title = "Weekly Reports"

        # Headers
        for col, header in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=header)

        # Data
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, value in enumerate(row_data, 1):
                ws.cell(row=row_idx, column=col_idx, value=value)

        # Auto-adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column].width = adjusted_width

        # Save to buffer
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        import base64
        content = base64.b64encode(output.read()).decode('utf-8')
        output.close()

        filename = f"weekly_reports_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"

        return filename, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", content, len(rows)

    # ==================== Utility Methods ====================

    def get_report_status_display(self, report: WeeklyReport) -> str:
        """Get human-readable status display."""
        status_map = {
            ReportStatus.DRAFT: "Draft",
            ReportStatus.SUBMITTED: "Submitted",
            ReportStatus.APPROVED: "Approved",
            ReportStatus.REJECTED: "Rejected",
            ReportStatus.RETURNED: "Returned for changes",
        }
        return status_map.get(report.status, report.status.value)

    def can_edit_report(self, report: WeeklyReport) -> bool:
        """Check if report can be edited."""
        if report.user_id != self.user.id:
            return False
        if report.status != ReportStatus.DRAFT:
            return False
        if self._is_past_deadline(report.week_start_date):
            return False
        return True

    def can_submit_report(self, report: WeeklyReport) -> bool:
        """Check if report can be submitted."""
        if report.user_id != self.user.id:
            return False
        if report.status != ReportStatus.DRAFT:
            return False
        if self._is_past_deadline(report.week_start_date):
            return False
        return True

    def get_report_audit_log(self, report_id: int) -> List[Dict[str, Any]]:
        """Get audit log for a report."""
        from sqlalchemy import text

        query = text("""
            SELECT * FROM audit_logs
            WHERE resource_type = 'report' AND resource_id = :report_id
            ORDER BY created_at DESC
        """)

        result = self.db.execute(query, {"report_id": report_id})
        return [dict(row._mapping) for row in result]
