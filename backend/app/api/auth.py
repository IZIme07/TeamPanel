"""
Authentication API endpoints for TeamPanel.
Handles user login, logout, token refresh, and user management.
"""
from datetime import datetime, timedelta
from enum import Enum
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, Role, RoleName
from app.services.user import UserService, initialize_default_roles, create_super_admin
from app.services.rbac import RBACService
from app.services.audit import AuditService, AuditAction, create_audit_table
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
)
from app.schemas.rbac import Scope, RolePermissionMatrix
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_refresh_token,
    get_password_hash,
    verify_password,
)
from app.core.config import settings
from app.api.deps import (
    CurrentUser,
    DBSession,
    RBAC,
    UserServiceDep,
    require_role,
    require_permission,
    get_current_user,
    get_current_superuser,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


def _role_name_to_str(value: object) -> str:
    """Normalize role names that may come as Enum or plain string."""
    if isinstance(value, Enum):
        return str(value.value)
    return str(value)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: DBSession,
    user_service: UserServiceDep,
    request: Request,
):
    """
    Register a new user.
    
    Creates a new user account with the Employee role by default.
    The user will be active immediately after registration.
    
    **Request Body:**
    - `email`: User's email address (must be unique)
    - `password`: Password (minimum 8 characters)
    - `name`: User's full name
    - `role_ids`: Optional list of role IDs to assign (requires admin)
    """
    # Ensure default roles exist
    initialize_default_roles(db)
    
    # Create user
    try:
        user = user_service.create_user(user_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_auth_action(
        action=AuditAction.USER_CREATE,
        user=user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        details={"email": user.email}
    )
    
    return user


@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DBSession,
    request: Request,
):
    """
    OAuth2 compatible login endpoint.
    
    Returns access token and refresh token.
    
    **Request Body (form-data):**
    - `username`: User's email address
    - `password`: User's password
    - `scope`: Optional scopes (not used in this implementation)
    
    **Response:**
    - `access_token`: JWT access token (expires in 30 minutes)
    - `refresh_token`: JWT refresh token (expires in 7 days)
    - `token_type`: Always "bearer"
    - `expires_in`: Access token expiration in seconds
    """
    user_service = UserService(db)
    
    # Authenticate user
    user = user_service.authenticate_user(form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate tokens
    role_names = [_role_name_to_str(role.name) for role in user.roles]
    
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "roles": role_names,
        }
    )
    
    refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "roles": role_names,
        }
    )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_auth_action(
        action=AuditAction.LOGIN,
        user=user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        details={"method": "oauth2"}
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/login/json", response_model=Token)
async def login_json(
    login_data: UserLogin,
    db: DBSession,
    request: Request,
):
    """
    Login endpoint with JSON body.
    
    Alternative to OAuth2 form-data login.
    
    **Request Body:**
    - `email`: User's email address
    - `password`: User's password
    """
    user_service = UserService(db)
    
    # Authenticate user
    user = user_service.authenticate_user(login_data.email, login_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate tokens
    role_names = [_role_name_to_str(role.name) for role in user.roles]
    
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "roles": role_names,
        }
    )
    
    refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "roles": role_names,
        }
    )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_auth_action(
        action=AuditAction.LOGIN,
        user=user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        details={"method": "json"}
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    token_request: RefreshTokenRequest,
    db: DBSession,
    request: Request,
):
    """
    Refresh access token using refresh token.
    
    **Request Body:**
    - `refresh_token`: Valid refresh token
    
    **Response:**
    - New access token and refresh token pair
    """
    # Verify refresh token
    payload = verify_refresh_token(token_request.refresh_token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user ID from token
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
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
    
    # Generate new tokens
    role_names = [_role_name_to_str(role.name) for role in user.roles]
    
    new_access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "roles": role_names,
        }
    )
    
    new_refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "roles": role_names,
        }
    )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_auth_action(
        action=AuditAction.TOKEN_REFRESH,
        user=user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    return Token(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout")
async def logout(
    logout_data: LogoutRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    response: Response,
):
    """
    Logout user and invalidate tokens.
    
    **Request Body:**
    - `refresh_token`: Refresh token to invalidate
    
    **Note:** In a production environment, you would add the token
    to a blacklist. For this implementation, we just clear cookies
    and log the action.
    """
    # Clear refresh token cookie if present
    response.delete_cookie("refresh_token")
    response.delete_cookie("access_token")
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_auth_action(
        action=AuditAction.LOGOUT,
        user=current_user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        details={"token_jti": verify_refresh_token(logout_data.refresh_token).get("jti") if verify_refresh_token(logout_data.refresh_token) else None}
    )
    
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=CurrentUserResponse)
async def get_current_user_info(
    current_user: CurrentUser,
    db: DBSession,
    rbac: RBAC,
):
    """
    Get current authenticated user information.
    
    Returns detailed information about the current user including:
    - Basic profile information
    - Roles
    - Scopes/permissions
    - Accessible project IDs
    """
    return CurrentUserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        roles=[_role_name_to_str(role.name) for role in current_user.roles],
        scopes=rbac.get_user_scopes(),
        permissions=rbac.get_user_permissions_list(),
        accessible_project_ids=list(rbac.accessible_project_ids),
    )


@router.get("/me/full", response_model=UserResponse)
async def get_current_user_full(
    current_user: CurrentUser,
    db: DBSession,
):
    """
    Get current user with full details including projects.
    """
    user_service = UserService(db)
    
    # Get accessible projects
    projects = user_service.get_user_accessible_projects(current_user.id)
    
    # Build project summaries
    project_summaries = []
    for project in projects:
        access_level = current_user.project_access
        level = "read"
        for access in access_level:
            if access.project_id == project.id:
                level = access.access_level.value
                break
        
        project_summaries.append({
            "id": project.id,
            "name": project.name,
            "code": project.code,
            "access_level": level,
        })
    
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        is_active=current_user.is_active,
        roles=current_user.roles,
        projects=project_summaries,
        created_at=current_user.created_at,
    )


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_data: UserUpdate,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    user_service: UserServiceDep,
):
    """
    Update current user profile.
    
    **Request Body:**
    - `name`: New name (optional)
    - `email`: New email (optional, must be unique)
    """
    updated_user = user_service.update_user(current_user.id, user_data)
    
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_resource_action(
        action=AuditAction.USER_UPDATE,
        user=current_user,
        resource_type="user",
        resource_id=current_user.id,
        changes=user_data.model_dump(exclude_unset=True),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    return updated_user


@router.post("/me/change-password")
async def change_password(
    password_data: UserPasswordChange,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
    user_service: UserServiceDep,
):
    """
    Change current user password.
    
    **Request Body:**
    - `current_password`: Current password for verification
    - `new_password`: New password (minimum 8 characters)
    """
    success, message = user_service.change_password(
        current_user.id,
        password_data.current_password,
        password_data.new_password
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_auth_action(
        action=AuditAction.PASSWORD_CHANGE,
        user=current_user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    return {"message": "Password changed successfully"}


# Admin endpoints for user management

@router.get("/users", response_model=List[UserResponse])
async def list_users(
    current_user: Annotated[User, Depends(require_role(RoleName.ADMIN, RoleName.SUPER_ADMIN))],
    db: DBSession,
    skip: int = 0,
    limit: int = 100,
    include_inactive: bool = False,
):
    """
    List all users (Admin only).
    
    **Query Parameters:**
    - `skip`: Number of records to skip (pagination)
    - `limit`: Maximum number of records to return
    - `include_inactive`: Whether to include inactive users
    """
    user_service = UserService(db)
    users = user_service.get_all_users(skip=skip, limit=limit, include_inactive=include_inactive)
    return users


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: Annotated[User, Depends(require_role(RoleName.ADMIN, RoleName.SUPER_ADMIN))],
    db: DBSession,
    user_service: UserServiceDep,
):
    """
    Get user by ID (Admin only).
    """
    user = user_service.get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user_admin(
    user_data: UserCreate,
    current_user: Annotated[User, Depends(require_role(RoleName.ADMIN, RoleName.SUPER_ADMIN))],
    db: DBSession,
    request: Request,
    user_service: UserServiceDep,
):
    """
    Create a new user (Admin only).
    
    **Request Body:**
    - `email`: User's email address
    - `password`: Password (minimum 8 characters)
    - `name`: User's full name
    - `role_ids`: List of role IDs to assign
    """
    try:
        user = user_service.create_user(user_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_resource_action(
        action=AuditAction.USER_CREATE,
        user=current_user,
        resource_type="user",
        resource_id=user.id,
        changes={"email": user.email, "role_ids": user_data.role_ids},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    return user


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    current_user: Annotated[User, Depends(require_role(RoleName.SUPER_ADMIN))],
    db: DBSession,
    request: Request,
    user_service: UserServiceDep,
):
    """
    Delete a user (SuperAdmin only).
    
    This is a soft delete - the user is marked as inactive.
    """
    success, message = user_service.deactivate_user(user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_resource_action(
        action=AuditAction.USER_DEACTIVATE,
        user=current_user,
        resource_type="user",
        resource_id=user_id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    return {"message": "User deleted successfully"}


@router.post("/users/{user_id}/roles/{role_id}")
async def assign_role_to_user(
    user_id: int,
    role_id: int,
    current_user: Annotated[User, Depends(require_role(RoleName.ADMIN, RoleName.SUPER_ADMIN))],
    db: DBSession,
    request: Request,
    user_service: UserServiceDep,
):
    """
    Assign a role to a user (Admin only).
    """
    success, message = user_service.assign_role(user_id, role_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_resource_action(
        action=AuditAction.ROLE_ASSIGN,
        user=current_user,
        resource_type="user",
        resource_id=user_id,
        changes={"role_id": role_id},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    return {"message": message}


@router.delete("/users/{user_id}/roles/{role_id}")
async def revoke_role_from_user(
    user_id: int,
    role_id: int,
    current_user: Annotated[User, Depends(require_role(RoleName.ADMIN, RoleName.SUPER_ADMIN))],
    db: DBSession,
    request: Request,
    user_service: UserServiceDep,
):
    """
    Revoke a role from a user (Admin only).
    """
    success, message = user_service.revoke_role(user_id, role_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    # Audit log
    audit_service = AuditService(db)
    audit_service.log_resource_action(
        action=AuditAction.ROLE_REVOKE,
        user=current_user,
        resource_type="user",
        resource_id=user_id,
        changes={"role_id": role_id},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    return {"message": message}


@router.get("/roles", response_model=List[dict])
async def list_roles(
    current_user: CurrentUser,
    db: DBSession,
):
    """
    List all available roles.
    """
    roles = db.query(Role).all()
    return [{"id": role.id, "name": _role_name_to_str(role.name)} for role in roles]


@router.get("/permissions")
async def get_user_permissions(
    current_user: CurrentUser,
    rbac: RBAC,
):
    """
    Get current user's permissions.
    
    Returns all scopes/permissions available to the current user
    based on their roles.
    """
    return {
        "scopes": [scope.value for scope in rbac.get_user_scopes()],
        "roles": [_role_name_to_str(role.name) for role in current_user.roles],
    }


# Initialize default roles on startup
@router.on_event("startup")
async def startup_event():
    """Initialize default roles on application startup."""
    from app.db.session import engine
    from app.db.base import Base
    from sqlalchemy import text

    # Create audit log table (already created by Base.metadata.create_all)
    # create_audit_table(db) - Disabled for SQLite compatibility

    with Session(engine) as db:
        # Initialize default roles
        initialize_default_roles(db)
        
        # Create default super admin if none exists
        from app.models.user import user_role
        super_admin_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN).first()
        if super_admin_role:
            super_admin = db.query(User).join(user_role, User.id == user_role.c.user_id).filter(
                user_role.c.role_id == super_admin_role.id
            ).first()
        else:
            super_admin = None
        if not super_admin:
            create_super_admin(
                db=db,
                email="admin@teampanel.local",
                password="admin123",
                name="System Administrator"
            )
