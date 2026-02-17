"""
User Service for TeamPanel.
Handles user-related business logic for authentication and authorization.
"""
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select

from app.models.user import User, Role, RoleName, UserProjectAccess, AccessLevel, AuditLog
from app.models.project import Project
from app.core.security import get_password_hash, verify_password
from app.schemas.auth import UserCreate, UserUpdate
from app.schemas.rbac import Scope, RolePermissionMatrix

if TYPE_CHECKING:
    from app.services.audit import AuditService


class UserService:
    """
    Service for handling user operations.
    
    Provides:
    - User authentication
    - User CRUD operations
    - Role management
    - Project access management
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID with roles loaded."""
        return self.db.query(User).options(
            joinedload(User.roles)
        ).filter(User.id == user_id).first()
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email with roles loaded."""
        return self.db.query(User).options(
            joinedload(User.roles)
        ).filter(User.email == email).first()
    
    def get_user_by_email_with_projects(self, email: str) -> Optional[User]:
        """Get user by email with roles and project access loaded."""
        return self.db.query(User).options(
            joinedload(User.roles),
            joinedload(User.project_access),
            joinedload(User.project_memberships)
        ).filter(User.email == email).first()
    
    def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """
        Authenticate a user by email and password.
        
        Returns:
            User object if authentication successful, None otherwise
        """
        user = self.get_user_by_email(email)
        if not user:
            return None
        
        if not verify_password(password, user.hashed_password if hasattr(user, 'hashed_password') else ""):
            return None
        
        if not user.is_active:
            return None
        
        return user
    
    def create_user(
        self,
        user_data: UserCreate,
        default_role: RoleName = RoleName.EMPLOYEE
    ) -> User:
        """
        Create a new user.
        
        Args:
            user_data: User creation data
            default_role: Default role to assign if no roles specified
        
        Returns:
            Created User object
        """
        # Check if email already exists
        existing_user = self.get_user_by_email(user_data.email)
        if existing_user:
            raise ValueError(f"User with email {user_data.email} already exists")
        
        # Create user
        user = User(
            email=user_data.email,
            name=user_data.name,
            is_active=True,
            created_at=datetime.utcnow()
        )
        
        # Hash password - we need to add hashed_password attribute
        # Since the User model doesn't have this field, we'll need to add it
        # For now, we'll handle this in the database initialization
        user.hashed_password = get_password_hash(user_data.password)
        
        # Assign roles
        if user_data.role_ids:
            roles = self.db.query(Role).filter(Role.id.in_(user_data.role_ids)).all()
            user.roles = roles
        else:
            # Assign default role
            default_role_obj = self.db.query(Role).filter(Role.name == default_role).first()
            if default_role_obj:
                user.roles = [default_role_obj]
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def update_user(self, user_id: int, user_data: UserUpdate) -> Optional[User]:
        """
        Update user information.
        
        Args:
            user_id: ID of user to update
            user_data: Update data
        
        Returns:
            Updated User object or None if not found
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        
        update_data = user_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            if value is not None:
                setattr(user, field, value)
        
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str
    ) -> Tuple[bool, str]:
        """
        Change user password.
        
        Args:
            user_id: ID of user
            current_password: Current password for verification
            new_password: New password to set
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        # Verify current password
        if not hasattr(user, 'hashed_password') or not verify_password(
            current_password,
            user.hashed_password
        ):
            return False, "Current password is incorrect"
        
        # Update password
        user.hashed_password = get_password_hash(new_password)
        self.db.commit()
        
        return True, "Password changed successfully"
    
    def deactivate_user(self, user_id: int) -> Tuple[bool, str]:
        """
        Deactivate a user (soft delete).
        
        Args:
            user_id: ID of user to deactivate
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        user.is_active = False
        self.db.commit()
        
        return True, "User deactivated"
    
    def activate_user(self, user_id: int) -> Tuple[bool, str]:
        """
        Activate a user.
        
        Args:
            user_id: ID of user to activate
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        user.is_active = True
        self.db.commit()
        
        return True, "User activated"
    
    def assign_role(self, user_id: int, role_id: int) -> Tuple[bool, str]:
        """
        Assign a role to a user.
        
        Args:
            user_id: ID of user
            role_id: ID of role to assign
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        role = self.db.query(Role).filter(Role.id == role_id).first()
        if not role:
            return False, "Role not found"
        
        # Check if role already assigned
        if role in user.roles:
            return False, "Role already assigned"
        
        user.roles.append(role)
        self.db.commit()
        
        return True, f"Role {role.name} assigned"
    
    def revoke_role(self, user_id: int, role_id: int) -> Tuple[bool, str]:
        """
        Revoke a role from a user.
        
        Args:
            user_id: ID of user
            role_id: ID of role to revoke
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        role = self.db.query(Role).filter(Role.id == role_id).first()
        if not role:
            return False, "Role not found"
        
        if role not in user.roles:
            return False, "Role not assigned"
        
        user.roles.remove(role)
        self.db.commit()
        
        return True, f"Role {role.name} revoked"
    
    def grant_project_access(
        self,
        user_id: int,
        project_id: int,
        access_level: AccessLevel = AccessLevel.READ
    ) -> Tuple[bool, str]:
        """
        Grant project access to a user.
        
        Args:
            user_id: ID of user
            project_id: ID of project
            access_level: Access level to grant
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return False, "Project not found"
        
        # Check if access already exists
        existing_access = self.db.query(UserProjectAccess).filter(
            UserProjectAccess.user_id == user_id,
            UserProjectAccess.project_id == project_id
        ).first()
        
        if existing_access:
            existing_access.access_level = access_level
        else:
            access = UserProjectAccess(
                user_id=user_id,
                project_id=project_id,
                access_level=access_level
            )
            self.db.add(access)
        
        self.db.commit()
        
        return True, f"Project access granted with level {access_level}"
    
    def revoke_project_access(self, user_id: int, project_id: int) -> Tuple[bool, str]:
        """
        Revoke project access from a user.
        
        Args:
            user_id: ID of user
            project_id: ID of project
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        access = self.db.query(UserProjectAccess).filter(
            UserProjectAccess.user_id == user_id,
            UserProjectAccess.project_id == project_id
        ).first()
        
        if not access:
            return False, "Access not found"
        
        self.db.delete(access)
        self.db.commit()
        
        return True, "Project access revoked"
    
    def get_all_users(
        self,
        skip: int = 0,
        limit: int = 100,
        include_inactive: bool = False
    ) -> List[User]:
        """
        Get all users with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            include_inactive: Whether to include inactive users
        
        Returns:
            List of User objects
        """
        query = self.db.query(User).options(joinedload(User.roles))
        
        if not include_inactive:
            query = query.filter(User.is_active == True)
        
        return query.offset(skip).limit(limit).all()
    
    def get_user_roles(self, user_id: int) -> List[Role]:
        """Get all roles for a user."""
        user = self.get_user_by_id(user_id)
        if not user:
            return []
        return user.roles
    
    def get_user_permissions(self, user_id: int) -> List[Scope]:
        """Get all permissions for a user based on their roles."""
        user = self.get_user_by_id(user_id)
        if not user:
            return []
        
        role_names = [role.name for role in user.roles]
        return list(RolePermissionMatrix.get_all_permissions(role_names))
    
    def get_user_accessible_projects(self, user_id: int) -> List[Project]:
        """Get all projects accessible by a user."""
        user = self.get_user_by_id(user_id)
        if not user:
            return []
        
        project_ids = set()
        
        # Get projects from direct access rules
        for access in user.project_access:
            project_ids.add(access.project_id)
        
        # Get projects from project memberships
        for membership in user.project_memberships:
            project_ids.add(membership.project_id)
        
        # SuperAdmin and Admin have access to all active projects
        role_names = [role.name for role in user.roles]
        if RoleName.SUPER_ADMIN in role_names or RoleName.ADMIN in role_names:
            return self.db.query(Project).filter(Project.is_active == True).all()
        
        if not project_ids:
            return []
        
        return self.db.query(Project).filter(Project.id.in_(project_ids)).all()


def initialize_default_roles(db: Session) -> None:
    """
    Initialize default roles in the database.
    
    Should be called during application startup or database initialization.
    """
    default_roles = [
        RoleName.EMPLOYEE,
        RoleName.ADMIN,
        RoleName.FINANCE,
        RoleName.PM,
        RoleName.SUPER_ADMIN,
    ]
    
    for role_name in default_roles:
        existing = db.query(Role).filter(Role.name == role_name).first()
        if not existing:
            role = Role(name=role_name)
            db.add(role)
    
    db.commit()


def create_super_admin(
    db: Session,
    email: str,
    password: str,
    name: str = "Super Admin"
) -> Optional[User]:
    """
    Create a super admin user.
    
    Args:
        db: Database session
        email: Admin email
        password: Admin password
        name: Admin name
    
    Returns:
        Created User object or None if failed
    """
    # Check if user already exists
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return None
    
    # Get SuperAdmin role
    super_admin_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN).first()
    if not super_admin_role:
        # Create roles if they don't exist
        initialize_default_roles(db)
        super_admin_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN).first()
    
    # Create user
    user = User(
        email=email,
        name=name,
        is_active=True,
        created_at=datetime.utcnow(),
        roles=[super_admin_role] if super_admin_role else []
    )
    user.hashed_password = get_password_hash(password)
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user
