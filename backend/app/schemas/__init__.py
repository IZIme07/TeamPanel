"""
Schemas package for TeamPanel.
Contains Pydantic models for request/response validation.
"""

from app.schemas.auth import (
    Token,
    TokenData,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
    UserPasswordChange,
    CurrentUserResponse,
    RefreshTokenRequest,
    LogoutRequest,
    ProjectSummary,
    UserInDB,
)

from app.schemas.rbac import (
    RoleName,
    Scope,
    AccessLevel,
    Permission,
    RoleResponse,
    RoleCreate,
    RoleUpdate,
    RolePermissionMatrix,
    SCOPE_DESCRIPTIONS,
)

__all__ = [
    # Auth schemas
    "Token",
    "TokenData",
    "UserCreate",
    "UserLogin",
    "UserResponse",
    "UserUpdate",
    "UserPasswordChange",
    "CurrentUserResponse",
    "RefreshTokenRequest",
    "LogoutRequest",
    "ProjectSummary",
    "UserInDB",
    # RBAC schemas
    "RoleName",
    "Scope",
    "AccessLevel",
    "Permission",
    "RoleResponse",
    "RoleCreate",
    "RoleUpdate",
    "RolePermissionMatrix",
    "SCOPE_DESCRIPTIONS",
]
