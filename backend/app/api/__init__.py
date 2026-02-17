"""
API package for TeamPanel.
Contains FastAPI routers and dependencies.
"""

from app.api.auth import router as auth_router
from app.api.deps import (
    get_current_user,
    get_current_active_user,
    get_current_superuser,
    require_role,
    require_permission,
    check_scope,
    get_rbac_service,
    get_user_service,
    CurrentUser,
    CurrentSuperUser,
    ActiveUser,
    DBSession,
    RBAC,
    UserServiceDep,
)

__all__ = [
    "auth_router",
    "get_current_user",
    "get_current_active_user",
    "get_current_superuser",
    "require_role",
    "require_permission",
    "check_scope",
    "get_rbac_service",
    "get_user_service",
    "CurrentUser",
    "CurrentSuperUser",
    "ActiveUser",
    "DBSession",
    "RBAC",
    "UserServiceDep",
]
