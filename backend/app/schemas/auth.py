"""
Authentication schemas for TeamPanel.
Contains Pydantic models for JWT tokens, user registration, and login.
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator

from app.schemas.rbac import RoleResponse, Scope


class Token(BaseModel):
    """JWT token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(default=1800, description="Access token expiration in seconds")


class TokenData(BaseModel):
    """Decoded JWT token data."""
    user_id: int
    email: str
    roles: List[str] = []
    scopes: List[Scope] = []
    jti: Optional[str] = None  # JWT ID for refresh tokens


class UserCreate(BaseModel):
    """Schema for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    name: str = Field(..., min_length=1, max_length=255)
    role_ids: List[int] = Field(default_factory=list, description="Optional role IDs to assign")


class UserLogin(BaseModel):
    """Schema for user login."""
    email: str = Field(..., min_length=3, max_length=255)
    password: str

    @field_validator("email")
    @classmethod
    def validate_email_like(cls, value: str) -> str:
        if "@" not in value:
            raise ValueError("Email must contain '@'")
        return value.strip().lower()


class UserUpdate(BaseModel):
    """Schema for updating user profile."""
    name: Optional[str] = Field(default=None, max_length=255)
    email: Optional[EmailStr] = None


class UserPasswordChange(BaseModel):
    """Schema for changing user password."""
    current_password: str
    new_password: str = Field(..., min_length=8)


class ProjectSummary(BaseModel):
    """Summary of a project for user response."""
    id: int
    name: str
    code: str
    access_level: str
    
    model_config = ConfigDict(from_attributes=True)


class UserResponse(BaseModel):
    """Schema for user response with roles and projects."""
    id: int
    email: str
    name: str
    is_active: bool
    roles: List[RoleResponse] = []
    projects: List[ProjectSummary] = []
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class UserInDB(UserResponse):
    """User schema with hashed password (internal use)."""
    hashed_password: str


class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request."""
    refresh_token: str


class LogoutRequest(BaseModel):
    """Schema for logout request (for token blacklisting)."""
    refresh_token: str


class CurrentUserResponse(BaseModel):
    """Response for current user endpoint with permissions."""
    id: int
    email: str
    name: str
    roles: List[str]
    scopes: List[Scope]
    permissions: List[str]
    accessible_project_ids: List[int]
