"""
RBAC (Role-Based Access Control) schemas for TeamPanel.
Contains role definitions, scopes, and permission matrix.
"""
from enum import Enum
from typing import Dict, List, Set
from pydantic import BaseModel


class RoleName(str, Enum):
    """Available role names in the system."""
    EMPLOYEE = "Employee"
    ADMIN = "Admin"
    FINANCE = "Finance"
    PM = "PM"
    SUPER_ADMIN = "SuperAdmin"


class Scope(str, Enum):
    """Available scopes for resource access."""
    # User scopes
    USERS_READ = "users:read"
    USERS_WRITE = "users:write"
    USERS_DELETE = "users:delete"
    
    # Project scopes
    PROJECTS_READ = "projects:read"
    PROJECTS_WRITE = "projects:write"
    PROJECTS_DELETE = "projects:delete"
    PROJECTS_ADMIN = "projects:admin"
    
    # Task scopes
    TASKS_READ = "tasks:read"
    TASKS_WRITE = "tasks:write"
    TASKS_DELETE = "tasks:delete"
    
    # Compensation scopes
    COMPENSATIONS_READ = "compensations:read"
    COMPENSATIONS_WRITE = "compensations:write"
    COMPENSATIONS_DELETE = "compensations:delete"
    COMPENSATIONS_APPROVE = "compensations:approve"
    COMPENSATIONS_PAY = "compensations:pay"
    
    # Report scopes
    REPORTS_READ = "reports:read"
    REPORTS_WRITE = "reports:write"
    REPORTS_DELETE = "reports:delete"
    REPORTS_APPROVE = "reports:approve"
    
    # TimeLog scopes
    TIMELOGS_READ = "timelogs:read"
    TIMELOGS_WRITE = "timelogs:write"
    TIMELOGS_DELETE = "timelogs:delete"
    
    # Salary scopes
    SALARIES_READ = "salaries:read"
    SALARIES_WRITE = "salaries:write"
    SALARIES_DELETE = "salaries:delete"
    
    # Team scopes
    TEAMS_READ = "teams:read"
    TEAMS_WRITE = "teams:write"
    
    # Audit scopes
    AUDIT_READ = "audit:read"
    
    # System scopes
    SYSTEM_ADMIN = "system:admin"


class AccessLevel(str, Enum):
    """Access levels for resources."""
    NONE = "none"
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


class Permission(BaseModel):
    """Permission definition."""
    scope: Scope
    description: str


class RoleResponse(BaseModel):
    """Role response schema."""
    id: int
    name: str
    
    model_config = {"from_attributes": True}


class RoleCreate(BaseModel):
    """Role creation schema."""
    name: str


class RoleUpdate(BaseModel):
    """Role update schema."""
    name: str


class RolePermissionMatrix:
    """
    Permission matrix defining what each role can do.
    
    Matrix:
    - Employee: свои компенсации/отчёты/задачи
    - Admin: все в scope + approve compensations
    - Finance: salaries + project costs + mark paid
    - PM: проекты + задачи + отчёты в scope
    - SuperAdmin: всё
    """
    
    # Base permissions for each role
    ROLE_PERMISSIONS: Dict[RoleName, Set[Scope]] = {
        RoleName.EMPLOYEE: {
            # Can read own profile
            Scope.USERS_READ,
            # Can read/write own tasks
            Scope.TASKS_READ,
            Scope.TASKS_WRITE,
            # Can read/write own compensations
            Scope.COMPENSATIONS_READ,
            Scope.COMPENSATIONS_WRITE,
            # Can read/write own reports
            Scope.REPORTS_READ,
            Scope.REPORTS_WRITE,
            # Can read/write own time logs
            Scope.TIMELOGS_READ,
            Scope.TIMELOGS_WRITE,
            # Can read projects they have access to
            Scope.PROJECTS_READ,
            # Can read teams
            Scope.TEAMS_READ,
        },
        RoleName.ADMIN: {
            # All employee permissions
            Scope.USERS_READ,
            Scope.USERS_WRITE,
            Scope.TASKS_READ,
            Scope.TASKS_WRITE,
            Scope.TASKS_DELETE,
            Scope.COMPENSATIONS_READ,
            Scope.COMPENSATIONS_WRITE,
            Scope.COMPENSATIONS_APPROVE,
            Scope.REPORTS_READ,
            Scope.REPORTS_WRITE,
            Scope.REPORTS_APPROVE,
            Scope.TIMELOGS_READ,
            Scope.TIMELOGS_WRITE,
            Scope.TIMELOGS_DELETE,
            Scope.PROJECTS_READ,
            Scope.PROJECTS_WRITE,
            Scope.TEAMS_READ,
            Scope.TEAMS_WRITE,
            Scope.AUDIT_READ,
        },
        RoleName.FINANCE: {
            # Can read all users
            Scope.USERS_READ,
            # Can read all projects
            Scope.PROJECTS_READ,
            # Can read/write compensations
            Scope.COMPENSATIONS_READ,
            Scope.COMPENSATIONS_WRITE,
            Scope.COMPENSATIONS_APPROVE,
            Scope.COMPENSATIONS_PAY,
            # Can read/write salaries
            Scope.SALARIES_READ,
            Scope.SALARIES_WRITE,
            # Can read reports
            Scope.REPORTS_READ,
            # Can read time logs
            Scope.TIMELOGS_READ,
            # Can read teams
            Scope.TEAMS_READ,
            # Can read audit logs
            Scope.AUDIT_READ,
        },
        RoleName.PM: {
            # Can read users
            Scope.USERS_READ,
            # Full project management
            Scope.PROJECTS_READ,
            Scope.PROJECTS_WRITE,
            # Full task management
            Scope.TASKS_READ,
            Scope.TASKS_WRITE,
            Scope.TASKS_DELETE,
            # Can read compensations in their projects
            Scope.COMPENSATIONS_READ,
            # Can read/write/approve reports in their projects
            Scope.REPORTS_READ,
            Scope.REPORTS_WRITE,
            Scope.REPORTS_APPROVE,
            # Can read/write time logs
            Scope.TIMELOGS_READ,
            Scope.TIMELOGS_WRITE,
            # Can read teams
            Scope.TEAMS_READ,
        },
        RoleName.SUPER_ADMIN: {
            # All permissions
            Scope.USERS_READ,
            Scope.USERS_WRITE,
            Scope.USERS_DELETE,
            Scope.PROJECTS_READ,
            Scope.PROJECTS_WRITE,
            Scope.PROJECTS_DELETE,
            Scope.PROJECTS_ADMIN,
            Scope.TASKS_READ,
            Scope.TASKS_WRITE,
            Scope.TASKS_DELETE,
            Scope.COMPENSATIONS_READ,
            Scope.COMPENSATIONS_WRITE,
            Scope.COMPENSATIONS_DELETE,
            Scope.COMPENSATIONS_APPROVE,
            Scope.COMPENSATIONS_PAY,
            Scope.REPORTS_READ,
            Scope.REPORTS_WRITE,
            Scope.REPORTS_DELETE,
            Scope.REPORTS_APPROVE,
            Scope.TIMELOGS_READ,
            Scope.TIMELOGS_WRITE,
            Scope.TIMELOGS_DELETE,
            Scope.SALARIES_READ,
            Scope.SALARIES_WRITE,
            Scope.SALARIES_DELETE,
            Scope.TEAMS_READ,
            Scope.TEAMS_WRITE,
            Scope.AUDIT_READ,
            Scope.SYSTEM_ADMIN,
        },
    }
    
    # Resource-specific permissions
    RESOURCE_SCOPES: Dict[str, List[Scope]] = {
        "compensations": [
            Scope.COMPENSATIONS_READ,
            Scope.COMPENSATIONS_WRITE,
            Scope.COMPENSATIONS_DELETE,
            Scope.COMPENSATIONS_APPROVE,
            Scope.COMPENSATIONS_PAY,
        ],
        "reports": [
            Scope.REPORTS_READ,
            Scope.REPORTS_WRITE,
            Scope.REPORTS_DELETE,
            Scope.REPORTS_APPROVE,
        ],
        "tasks": [
            Scope.TASKS_READ,
            Scope.TASKS_WRITE,
            Scope.TASKS_DELETE,
        ],
        "projects": [
            Scope.PROJECTS_READ,
            Scope.PROJECTS_WRITE,
            Scope.PROJECTS_DELETE,
            Scope.PROJECTS_ADMIN,
        ],
        "salaries": [
            Scope.SALARIES_READ,
            Scope.SALARIES_WRITE,
            Scope.SALARIES_DELETE,
        ],
        "timelogs": [
            Scope.TIMELOGS_READ,
            Scope.TIMELOGS_WRITE,
            Scope.TIMELOGS_DELETE,
        ],
        "users": [
            Scope.USERS_READ,
            Scope.USERS_WRITE,
            Scope.USERS_DELETE,
        ],
        "teams": [
            Scope.TEAMS_READ,
            Scope.TEAMS_WRITE,
        ],
    }
    
    @classmethod
    def get_role_permissions(cls, role_name: RoleName) -> Set[Scope]:
        """Get all permissions for a role."""
        return cls.ROLE_PERMISSIONS.get(role_name, set())
    
    @classmethod
    def get_all_permissions(cls, role_names: List[RoleName]) -> Set[Scope]:
        """Get combined permissions for multiple roles."""
        all_permissions = set()
        for role_name in role_names:
            all_permissions.update(cls.get_role_permissions(role_name))
        return all_permissions
    
    @classmethod
    def has_permission(cls, role_names: List[RoleName], scope: Scope) -> bool:
        """Check if any of the roles has the specified permission."""
        all_permissions = cls.get_all_permissions(role_names)
        return scope in all_permissions
    
    @classmethod
    def has_any_permission(cls, role_names: List[RoleName], scopes: List[Scope]) -> bool:
        """Check if any of the roles has any of the specified permissions."""
        all_permissions = cls.get_all_permissions(role_names)
        return bool(all_permissions.intersection(scopes))
    
    @classmethod
    def has_all_permissions(cls, role_names: List[RoleName], scopes: List[Scope]) -> bool:
        """Check if any of the roles has all of the specified permissions."""
        all_permissions = cls.get_all_permissions(role_names)
        return all(scopes) and set(scopes).issubset(all_permissions)
    
    @classmethod
    def get_resource_scopes(cls, resource: str) -> List[Scope]:
        """Get all scopes for a specific resource."""
        return cls.RESOURCE_SCOPES.get(resource, [])


# Scope descriptions for API documentation
SCOPE_DESCRIPTIONS: Dict[Scope, str] = {
    Scope.USERS_READ: "Read user information",
    Scope.USERS_WRITE: "Create and update users",
    Scope.USERS_DELETE: "Delete users",
    Scope.PROJECTS_READ: "Read project information",
    Scope.PROJECTS_WRITE: "Create and update projects",
    Scope.PROJECTS_DELETE: "Delete projects",
    Scope.PROJECTS_ADMIN: "Full project administration",
    Scope.TASKS_READ: "Read task information",
    Scope.TASKS_WRITE: "Create and update tasks",
    Scope.TASKS_DELETE: "Delete tasks",
    Scope.COMPENSATIONS_READ: "Read compensation requests",
    Scope.COMPENSATIONS_WRITE: "Create and update compensation requests",
    Scope.COMPENSATIONS_DELETE: "Delete compensation requests",
    Scope.COMPENSATIONS_APPROVE: "Approve/reject compensation requests",
    Scope.COMPENSATIONS_PAY: "Mark compensations as paid",
    Scope.REPORTS_READ: "Read weekly reports",
    Scope.REPORTS_WRITE: "Create and update weekly reports",
    Scope.REPORTS_DELETE: "Delete weekly reports",
    Scope.REPORTS_APPROVE: "Approve/reject weekly reports",
    Scope.TIMELOGS_READ: "Read time logs",
    Scope.TIMELOGS_WRITE: "Create and update time logs",
    Scope.TIMELOGS_DELETE: "Delete time logs",
    Scope.SALARIES_READ: "Read salary information",
    Scope.SALARIES_WRITE: "Create and update salary records",
    Scope.SALARIES_DELETE: "Delete salary records",
    Scope.TEAMS_READ: "Read team information",
    Scope.TEAMS_WRITE: "Create and update teams",
    Scope.AUDIT_READ: "Read audit logs",
    Scope.SYSTEM_ADMIN: "Full system administration",
}
