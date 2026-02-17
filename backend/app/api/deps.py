"""
API Dependencies for TeamPanel.
Contains FastAPI dependencies for authentication and authorization.
"""
from enum import Enum
from functools import wraps
from typing import Annotated, Callable, List, Optional, Set
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, RoleName
from app.services.user import UserService
from app.services.rbac import RBACService
from app.schemas.rbac import Scope, RolePermissionMatrix
from app.schemas.auth import TokenData
from app.core.security import decode_access_token, verify_refresh_token


# HTTP Bearer token security scheme
security = HTTPBearer(auto_error=False)


def _role_name_to_str(value: object) -> str:
    """Normalize role names that may come as Enum or plain string."""
    if isinstance(value, Enum):
        return str(value.value)
    return str(value)


async def get_token_from_request(
    request: Request,
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security)]
) -> Optional[str]:
    """
    Extract token from request.
    
    Priority:
    1. Authorization header (Bearer token)
    2. Cookie (access_token)
    3. Query parameter (token)
    """
    # Try Authorization header first
    if credentials:
        return credentials.credentials
    
    # Try cookie
    token = request.cookies.get("access_token")
    if token:
        return token
    
    # Try query parameter
    token = request.query_params.get("token")
    if token:
        return token
    
    return None


async def get_current_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security)]
) -> User:
    """
    Get current authenticated user from JWT token.
    
    This dependency:
    1. Extracts token from request
    2. Validates and decodes the token
    3. Fetches user from database
    4. Verifies user is active
    
    Raises:
        HTTPException 401: If token is missing, invalid, or user not found
    """
    token = await get_token_from_request(request, credentials)
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Decode token
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract user ID
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user ID",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user from database
    user_service = UserService(db)
    user = user_service.get_user_by_id(int(user_id))
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is deactivated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Attach token data to request state for audit logging
    request.state.current_user_id = user.id
    request.state.token_payload = payload
    
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """
    Get current active user.
    
    This is a simpler version that just ensures the user is active.
    The main get_current_user already checks this, but this provides
    an additional layer of validation.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is deactivated",
        )
    return current_user


async def get_current_superuser(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """
    Get current user and verify they have SuperAdmin role.
    
    Raises:
        HTTPException 403: If user is not a SuperAdmin
    """
    role_names = [_role_name_to_str(role.name) for role in current_user.roles]
    if _role_name_to_str(RoleName.SUPER_ADMIN) not in role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="SuperAdmin privileges required",
        )
    return current_user


def require_role(*allowed_roles: RoleName):
    """
    Dependency factory for role-based access control.
    
    Usage:
        @router.get("/admin", dependencies=[Depends(require_role(RoleName.ADMIN))])
        async def admin_endpoint():
            ...
    
    Args:
        *allowed_roles: One or more RoleName values that are allowed
    """
    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        user_roles = [_role_name_to_str(role.name) for role in current_user.roles]
        allowed_role_names = [_role_name_to_str(role) for role in allowed_roles]
        
        # Check if user has any of the allowed roles
        if not any(role in user_roles for role in allowed_role_names):
            role_names = ", ".join(allowed_role_names)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {role_names}",
            )
        
        return current_user
    
    return role_checker


def require_permission(*required_scopes: Scope):
    """
    Dependency factory for scope-based access control.
    
    Usage:
        @router.get("/compensations", dependencies=[Depends(require_permission(Scope.COMPENSATIONS_READ))])
        async def list_compensations():
            ...
    
    Args:
        *required_scopes: One or more Scope values that are required
    """
    async def permission_checker(
        current_user: Annotated[User, Depends(get_current_user)],
        db: Annotated[Session, Depends(get_db)]
    ) -> User:
        rbac = RBACService(db, current_user)
        
        # Check if user has all required permissions
        missing_scopes = [scope for scope in required_scopes if not rbac.has_permission(scope)]
        
        if missing_scopes:
            scope_names = ", ".join(s.value for s in missing_scopes)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required permissions: {scope_names}",
            )
        
        return current_user
    
    return permission_checker


def require_any_permission(*allowed_scopes: List[Scope]):
    """
    Dependency factory for scope-based access control (any of).
    
    Usage:
        @router.get("/reports", dependencies=[Depends(require_any_permission([Scope.REPORTS_READ, Scope.REPORTS_WRITE]))])
        async def list_reports():
            ...
    
    Args:
        *allowed_scopes: Lists of Scope values - user needs at least one from any list
    """
    async def permission_checker(
        current_user: Annotated[User, Depends(get_current_user)],
        db: Annotated[Session, Depends(get_db)]
    ) -> User:
        rbac = RBACService(db, current_user)
        
        # Check if user has at least one permission from each group
        for scope_group in allowed_scopes:
            if not rbac.has_any_permission(scope_group):
                scope_names = ", ".join(s.value for s in scope_group)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Required one of permissions: {scope_names}",
                )
        
        return current_user
    
    return permission_checker


async def check_scope(
    scope: Scope,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
) -> bool:
    """
    Check if current user has a specific scope.
    
    This is a simpler dependency that returns a boolean.
    Use with caution as it doesn't raise an exception.
    
    Usage:
        @router.get("/items")
        async def get_items(
            has_scope: bool = Depends(check_scope(Scope.PROJECTS_READ)),
            ...
        ):
            if not has_scope:
                raise HTTPException(...)
    """
    rbac = RBACService(db, current_user)
    return rbac.has_permission(scope)


def get_rbac_service(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
) -> RBACService:
    """
    Get RBAC service for current user.
    
    Usage:
        @router.get("/projects")
        async def get_projects(
            rbac: RBACService = Depends(get_rbac_service),
            db: Session = Depends(get_db)
        ):
            projects = rbac.filter_projects_by_scope(db.query(Project))
    """
    return RBACService(db, current_user)


def get_user_service(
    db: Annotated[Session, Depends(get_db)]
) -> UserService:
    """Get user service instance."""
    return UserService(db)


async def get_refresh_token(
    request: Request,
    db: Annotated[Session, Depends(get_db)]
) -> TokenData:
    """
    Get and validate refresh token from request.
    
    Usage:
        @router.post("/refresh")
        async def refresh_token(
            token_data: TokenData = Depends(get_refresh_token)
        ):
            # Generate new access token
    """
    # Get token from request body or cookie
    body = await request.json() if request.method == "POST" else {}
    token = body.get("refresh_token") or request.cookies.get("refresh_token")
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify refresh token
    payload = verify_refresh_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract user ID
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token: missing user ID",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user from database
    user_service = UserService(db)
    user = user_service.get_user_by_id(int(user_id))
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Build token data
    role_names = [_role_name_to_str(role.name) for role in user.roles]
    return TokenData(
        user_id=user.id,
        email=user.email,
        roles=role_names,
        jti=payload.get("jti"),
    )


# Type aliases for cleaner dependency injection
CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentSuperUser = Annotated[User, Depends(get_current_superuser)]
ActiveUser = Annotated[User, Depends(get_current_active_user)]
DBSession = Annotated[Session, Depends(get_db)]
RBAC = Annotated[RBACService, Depends(get_rbac_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]


# Decorator-style dependencies for class-based views
def with_auth(func: Callable) -> Callable:
    """
    Decorator to add authentication to endpoint.
    
    Note: This is a simplified version. For proper FastAPI usage,
    use the Depends() function with get_current_user.
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # This is a placeholder - actual auth should use FastAPI dependencies
        return await func(*args, **kwargs)
    return wrapper
