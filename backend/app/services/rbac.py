"""
RBAC (Role-Based Access Control) Service for TeamPanel.
Handles permission checks, scope-based filtering, and access control.
"""
from datetime import datetime
from typing import TYPE_CHECKING, Dict, List, Optional, Set, Tuple
from sqlalchemy.orm import Session

from app.models.user import User, Role, RoleName, UserProjectAccess, AccessLevel
from app.models.project import Project, ProjectMember
from app.models.compensation import Compensation, CompensationStatus
from app.models.report import WeeklyReport, ReportStatus
from app.models.task import Task
from app.schemas.rbac import Scope, RolePermissionMatrix, RoleName as RoleNameEnum

if TYPE_CHECKING:
    from sqlalchemy.orm import Query


class RBACService:
    """
    Service for handling RBAC operations.
    
    Implements:
    - Permission matrix checks
    - Scope-based access control
    - Project/team scope filtering
    - Resource-specific permission checks
    """
    
    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user
        self._role_names: Optional[List[RoleName]] = None
        self._permissions: Optional[Set[Scope]] = None
        self._accessible_project_ids: Optional[Set[int]] = None
    
    @property
    def role_names(self) -> List[RoleName]:
        """Get list of role names for current user."""
        if self._role_names is None:
            self._role_names = [role.name for role in self.user.roles]
        return self._role_names
    
    @property
    def permissions(self) -> Set[Scope]:
        """Get all permissions for current user based on roles."""
        if self._permissions is None:
            self._permissions = RolePermissionMatrix.get_all_permissions(self.role_names)
        return self._permissions
    
    @property
    def accessible_project_ids(self) -> Set[int]:
        """Get all project IDs the user has access to."""
        if self._accessible_project_ids is None:
            project_ids = set()
            
            # Get projects from direct access rules
            for access in self.user.project_access:
                project_ids.add(access.project_id)
            
            # Get projects from project memberships
            for membership in self.user.project_memberships:
                project_ids.add(membership.project_id)
            
            # SuperAdmin and Admin have access to all active projects
            if RoleName.SUPER_ADMIN in self.role_names or RoleName.ADMIN in self.role_names:
                all_projects = self.db.query(Project.id).filter(Project.is_active == True).all()
                project_ids.update(p.id for p in all_projects)
            
            # PM has access to all projects they're not explicitly excluded from
            if RoleName.PM in self.role_names:
                all_projects = self.db.query(Project.id).filter(Project.is_active == True).all()
                project_ids.update(p.id for p in all_projects)
            
            self._accessible_project_ids = project_ids
        return self._accessible_project_ids
    
    def has_permission(self, scope: Scope) -> bool:
        """Check if user has a specific permission."""
        return scope in self.permissions
    
    def has_any_permission(self, scopes: List[Scope]) -> bool:
        """Check if user has any of the specified permissions."""
        return bool(self.permissions.intersection(scopes))
    
    def has_all_permissions(self, scopes: List[Scope]) -> bool:
        """Check if user has all of the specified permissions."""
        return bool(scopes) and set(scopes).issubset(self.permissions)
    
    def has_role(self, role_name: RoleName) -> bool:
        """Check if user has a specific role."""
        return role_name in self.role_names
    
    def has_any_role(self, role_names: List[RoleName]) -> bool:
        """Check if user has any of the specified roles."""
        return bool(set(self.role_names).intersection(role_names))
    
    def can_access_project(self, project_id: int) -> bool:
        """Check if user can access a specific project."""
        # SuperAdmin can access everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True
        
        return project_id in self.accessible_project_ids
    
    def get_project_access_level(self, project_id: int) -> Optional[AccessLevel]:
        """Get user's access level for a specific project."""
        # Check direct access rules
        access_rule = self.db.query(UserProjectAccess).filter(
            UserProjectAccess.user_id == self.user.id,
            UserProjectAccess.project_id == project_id
        ).first()
        
        if access_rule:
            return access_rule.access_level
        
        # Check project membership
        membership = self.db.query(ProjectMember).filter(
            ProjectMember.user_id == self.user.id,
            ProjectMember.project_id == project_id
        ).first()
        
        if membership:
            # Map membership role to access level
            if membership.role_in_project in ["admin", "owner", "lead"]:
                return AccessLevel.ADMIN
            elif membership.role_in_project in ["member", "contributor"]:
                return AccessLevel.WRITE
            else:
                return AccessLevel.READ
        
        # SuperAdmin and Admin have admin access to all projects
        if RoleName.SUPER_ADMIN in self.role_names or RoleName.ADMIN in self.role_names:
            return AccessLevel.ADMIN
        
        # PM has write access to all projects
        if RoleName.PM in self.role_names:
            return AccessLevel.WRITE
        
        return None
    
    def can_access_compensation(self, compensation_id: int) -> bool:
        """
        Check if user can access a specific compensation request.
        
        Rules:
        - Owner can always access
        - Admin/Finance can access all
        - PM can access compensations in their projects
        """
        compensation = self.db.query(Compensation).filter(
            Compensation.id == compensation_id
        ).first()
        
        if not compensation:
            return False
        
        # Owner can access
        if compensation.user_id == self.user.id:
            return True
        
        # SuperAdmin can access everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True
        
        # Finance can access all compensations
        if RoleName.FINANCE in self.role_names:
            return True
        
        # Admin can access all compensations
        if RoleName.ADMIN in self.role_names:
            return True
        
        # PM can access compensations in their projects
        if RoleName.PM in self.role_names:
            return compensation.project_id in self.accessible_project_ids
        
        return False
    
    def can_approve_compensation(self, compensation_id: int) -> bool:
        """
        Check if user can approve a specific compensation request.
        
        Rules:
        - Admin can approve
        - Finance can approve
        - PM can approve compensations in their projects (but not their own)
        """
        compensation = self.db.query(Compensation).filter(
            Compensation.id == compensation_id
        ).first()
        
        if not compensation:
            return False
        
        # Cannot approve own compensation
        if compensation.user_id == self.user.id:
            return False
        
        # Admin and Finance can approve all
        if RoleName.ADMIN in self.role_names or RoleName.FINANCE in self.role_names:
            return True
        
        # SuperAdmin can approve everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True
        
        # PM can approve compensations in their projects
        if RoleName.PM in self.role_names:
            return compensation.project_id in self.accessible_project_ids
        
        return False
    
    def can_mark_compensation_paid(self, compensation_id: int) -> bool:
        """
        Check if user can mark a compensation as paid.
        
        Rules:
        - Only Finance can mark as paid
        """
        return RoleName.FINANCE in self.role_names or RoleName.SUPER_ADMIN in self.role_names
    
    def can_access_report(self, report_id: int) -> bool:
        """
        Check if user can access a specific weekly report.
        
        Rules:
        - Owner can always access
        - Admin/PM can access reports in their scope
        - Finance can read all reports
        """
        from app.models.report import WeeklyReport
        
        report = self.db.query(WeeklyReport).filter(
            WeeklyReport.id == report_id
        ).first()
        
        if not report:
            return False
        
        # Owner can access
        if report.user_id == self.user.id:
            return True
        
        # SuperAdmin can access everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True
        
        # Finance can read all reports
        if RoleName.FINANCE in self.role_names:
            return True
        
        # Admin can access all reports
        if RoleName.ADMIN in self.role_names:
            return True
        
        # PM can access reports from users in their projects
        if RoleName.PM in self.role_names:
            # Get project IDs from report lines
            report_project_ids = set(
                line.project_id for line in report.lines
            )
            return bool(report_project_ids.intersection(self.accessible_project_ids))
        
        return False
    
    def can_approve_report(self, report_id: int) -> bool:
        """
        Check if user can approve a specific weekly report.
        
        Rules:
        - Admin can approve
        - PM can approve reports in their projects
        """
        from app.models.report import WeeklyReport
        
        report = self.db.query(WeeklyReport).filter(
            WeeklyReport.id == report_id
        ).first()
        
        if not report:
            return False
        
        # Cannot approve own report
        if report.user_id == self.user.id:
            return False
        
        # Admin can approve all
        if RoleName.ADMIN in self.role_names:
            return True
        
        # SuperAdmin can approve everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True
        
        # PM can approve reports in their projects
        if RoleName.PM in self.role_names:
            report_project_ids = set(
                line.project_id for line in report.lines
            )
            return bool(report_project_ids.intersection(self.accessible_project_ids))
        
        return False
    
    def can_access_task(self, task_id: int) -> bool:
        """
        Check if user can access a specific task.

        Rules:
        - Assignee can always access
        - Admin/PM can access tasks in their projects
        - Employee can access their own tasks
        """
        task = self.db.query(Task).filter(
            Task.id == task_id
        ).first()

        if not task:
            return False

        # Assignee can access
        if task.assignee_id == self.user.id:
            return True

        # SuperAdmin can access everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True

        # Admin can access all tasks
        if RoleName.ADMIN in self.role_names:
            return True

        # PM can access tasks in their projects
        if RoleName.PM in self.role_names:
            return task.project_id in self.accessible_project_ids

        return False

    def can_manage_task(self, task_id: int) -> bool:
        """
        Check if user can manage (edit/delete) a specific task.

        Rules:
        - Assignee can manage their own tasks
        - PM can manage tasks in their projects
        - Admin/SuperAdmin can manage all tasks
        """
        task = self.db.query(Task).filter(
            Task.id == task_id
        ).first()

        if not task:
            return False

        # SuperAdmin can manage everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True

        # Admin can manage all tasks
        if RoleName.ADMIN in self.role_names:
            return True

        # PM can manage tasks in their projects
        if RoleName.PM in self.role_names:
            return task.project_id in self.accessible_project_ids

        # Assignee can manage their own tasks
        if task.assignee_id == self.user.id:
            return True

        return False

    def can_assign_task(self, task_id: int) -> bool:
        """
        Check if user can assign/reassign a task.

        Rules:
        - PM can assign tasks in their projects
        - Admin/SuperAdmin can assign all tasks
        - Assignee cannot reassign their own tasks (only PM/Admin)
        """
        task = self.db.query(Task).filter(
            Task.id == task_id
        ).first()

        if not task:
            return False

        # SuperAdmin can assign everything
        if RoleName.SUPER_ADMIN in self.role_names:
            return True

        # Admin can assign all tasks
        if RoleName.ADMIN in self.role_names:
            return True

        # PM can assign tasks in their projects
        if RoleName.PM in self.role_names:
            return task.project_id in self.accessible_project_ids

        return False

    def can_log_time(self, project_id: int, task_id: Optional[int] = None) -> bool:
        """
        Check if user can log time to a project/task.

        Rules:
        - User must have access to the project
        - If task is specified, user must have access to the task
        """
        # Check project access
        if not self.can_access_project(project_id):
            return False

        # Check task access if specified
        if task_id:
            if not self.can_access_task(task_id):
                return False

        return True

    def filter_projects_by_scope(self, query: 'Query') -> 'Query':
        """Filter projects query to only include accessible projects."""
        # SuperAdmin sees all projects
        if RoleName.SUPER_ADMIN in self.role_names:
            return query
        
        # Filter by accessible project IDs
        return query.filter(Project.id.in_(self.accessible_project_ids))
    
    def filter_compensations_by_scope(self, query: 'Query') -> 'Query':
        """Filter compensations query based on user's scope."""
        # SuperAdmin and Finance see all compensations
        if RoleName.SUPER_ADMIN in self.role_names or RoleName.FINANCE in self.role_names:
            return query
        
        # Admin sees all compensations
        if RoleName.ADMIN in self.role_names:
            return query
        
        # PM sees compensations in their projects
        if RoleName.PM in self.role_names:
            return query.filter(Compensation.project_id.in_(self.accessible_project_ids))
        
        # Employee sees only their own compensations
        return query.filter(Compensation.user_id == self.user.id)
    
    def filter_reports_by_scope(self, query: 'Query') -> 'Query':
        """Filter weekly reports query based on user's scope."""
        # SuperAdmin and Finance see all reports
        if RoleName.SUPER_ADMIN in self.role_names or RoleName.FINANCE in self.role_names:
            return query
        
        # Admin sees all reports
        if RoleName.ADMIN in self.role_names:
            return query
        
        # PM sees reports in their projects
        if RoleName.PM in self.role_names:
            from app.models.report import WeeklyReportLine
            return query.join(WeeklyReportLine).filter(
                WeeklyReportLine.project_id.in_(self.accessible_project_ids)
            )
        
        # Employee sees only their own reports
        return query.filter(WeeklyReport.user_id == self.user.id)
    
    def filter_tasks_by_scope(self, query: 'Query') -> 'Query':
        """Filter tasks query based on user's scope."""
        # SuperAdmin and Admin see all tasks
        if RoleName.SUPER_ADMIN in self.role_names or RoleName.ADMIN in self.role_names:
            return query
        
        # PM sees tasks in their projects
        if RoleName.PM in self.role_names:
            return query.filter(Task.project_id.in_(self.accessible_project_ids))
        
        # Employee sees assigned tasks and tasks they created
        return query.filter(
            (Task.assignee_id == self.user.id)
        )
    
    def filter_time_logs_by_scope(self, query: 'Query') -> 'Query':
        """Filter time logs query based on user's scope."""
        from app.models.task import TimeLog

        # SuperAdmin, Admin, and Finance see all time logs
        if RoleName.SUPER_ADMIN in self.role_names or RoleName.ADMIN in self.role_names or RoleName.FINANCE in self.role_names:
            return query

        # PM sees time logs in their projects
        if RoleName.PM in self.role_names:
            return query.filter(TimeLog.project_id.in_(self.accessible_project_ids))

        # Employee sees only their own time logs
        return query.filter(TimeLog.user_id == self.user.id)
    
    def get_user_scopes(self) -> List[Scope]:
        """Get list of all scopes available to the user."""
        return list(self.permissions)
    
    def get_user_permissions_list(self) -> List[str]:
        """Get list of permission strings for the user."""
        return [scope.value for scope in self.permissions]
    
    def is_owner(self, resource_type: str, resource_id: int) -> bool:
        """
        Check if user is the owner of a resource.
        
        Args:
            resource_type: Type of resource ('compensation', 'report', 'task', 'timelog')
            resource_id: ID of the resource
        """
        if resource_type == "compensation":
            compensation = self.db.query(Compensation).filter(
                Compensation.id == resource_id
            ).first()
            return compensation and compensation.user_id == self.user.id
        
        elif resource_type == "report":
            from app.models.report import WeeklyReport
            report = self.db.query(WeeklyReport).filter(
                WeeklyReport.id == resource_id
            ).first()
            return report and report.user_id == self.user.id
        
        elif resource_type == "task":
            task = self.db.query(Task).filter(
                Task.id == resource_id
            ).first()
            return task and task.assignee_id == self.user.id
        
        elif resource_type == "timelog":
            from app.models.task import TimeLog
            timelog = self.db.query(TimeLog).filter(
                TimeLog.id == resource_id
            ).first()
            return timelog and timelog.user_id == self.user.id
        
        return False


def check_compensation_access(db: Session, user: User, compensation_id: int, action: str) -> Tuple[bool, str]:
    """
    Check if user can perform an action on a compensation.
    
    Returns:
        Tuple of (allowed: bool, reason: str)
    """
    rbac = RBACService(db, user)
    
    if action == "read":
        if rbac.can_access_compensation(compensation_id):
            return True, "Access granted"
        return False, "Access denied: Not owner or no project access"
    
    elif action == "write":
        if rbac.has_permission(Scope.COMPENSATIONS_WRITE):
            if rbac.is_owner("compensation", compensation_id) or RoleName.SUPER_ADMIN in rbac.role_names:
                return True, "Write access granted"
            return False, "Write denied: Not owner"
        return False, "Write denied: No permission"
    
    elif action == "approve":
        if rbac.can_approve_compensation(compensation_id):
            return True, "Approve access granted"
        return False, "Approve denied: No permission or own compensation"
    
    elif action == "pay":
        if rbac.can_mark_compensation_paid(compensation_id):
            return True, "Pay access granted"
        return False, "Pay denied: Finance role required"
    
    return False, f"Unknown action: {action}"


def check_report_access(db: Session, user: User, report_id: int, action: str) -> Tuple[bool, str]:
    """
    Check if user can perform an action on a weekly report.
    
    Returns:
        Tuple of (allowed: bool, reason: str)
    """
    rbac = RBACService(db, user)
    
    if action == "read":
        if rbac.can_access_report(report_id):
            return True, "Access granted"
        return False, "Access denied: Not owner or no project access"
    
    elif action == "write":
        if rbac.has_permission(Scope.REPORTS_WRITE):
            if rbac.is_owner("report", report_id) or RoleName.SUPER_ADMIN in rbac.role_names:
                return True, "Write access granted"
            return False, "Write denied: Not owner"
        return False, "Write denied: No permission"
    
    elif action == "approve":
        if rbac.can_approve_report(report_id):
            return True, "Approve access granted"
        return False, "Approve denied: No permission or own report"
    
    return False, f"Unknown action: {action}"


def check_task_access(db: Session, user: User, task_id: int, action: str) -> Tuple[bool, str]:
    """
    Check if user can perform an action on a task.
    
    Returns:
        Tuple of (allowed: bool, reason: str)
    """
    rbac = RBACService(db, user)
    
    if action == "read":
        if rbac.can_access_task(task_id):
            return True, "Access granted"
        return False, "Access denied"
    
    elif action == "write":
        if rbac.has_permission(Scope.TASKS_WRITE):
            if rbac.can_access_task(task_id):
                return True, "Write access granted"
            return False, "Write denied: No project access"
        return False, "Write denied: No permission"
    
    return False, f"Unknown action: {action}"
