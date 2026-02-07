"""
User Model with RBAC
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, ForeignKey, Enum, Table, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum
import uuid


def generate_user_id():
    """Generate unique user ID"""
    return f"usr_{uuid.uuid4().hex[:12]}"


class UserStatus(str, enum.Enum):
    """User status enum"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING = "pending"
    DELETED = "deleted"


class UserRole(str, enum.Enum):
    """User roles"""
    SUPER_ADMIN = "super_admin"
    TENANT_ADMIN = "tenant_admin"
    MANAGER = "manager"
    USER = "user"
    VIEWER = "viewer"


# Association table for user roles
user_roles_table = Table(
    'user_role_assignments',
    Base.metadata,
    Column('user_id', String(50), ForeignKey('users.id')),
    Column('role_id', Integer, ForeignKey('roles.id'))
)


class RolePermission(Base):
    """Role and Permission definitions"""
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    
    # Permissions as JSON array
    permissions = Column(JSON, default=list)
    
    # Scope
    is_system = Column(Boolean, default=False)  # Cannot be deleted
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    users = relationship("User", secondary=user_roles_table, back_populates="roles")
    
    def __repr__(self):
        return f"<Role {self.name}>"


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    id = Column(String(50), primary_key=True, default=generate_user_id)
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Profile
    email = Column(String(255), nullable=False, index=True)
    username = Column(String(100), nullable=True, unique=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(50), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    
    # Authentication
    password_hash = Column(String(255), nullable=False)
    
    # Status
    status = Column(Enum(UserStatus), default=UserStatus.PENDING, index=True)
    is_email_verified = Column(Boolean, default=False)
    is_phone_verified = Column(Boolean, default=False)
    
    # Role (primary role for quick access)
    primary_role = Column(Enum(UserRole), default=UserRole.USER)
    
    # MFA
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String(255), nullable=True)  # TOTP secret
    mfa_backup_codes = Column(JSON, nullable=True)
    
    # Security
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    last_login_ip = Column(String(45), nullable=True)
    password_changed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Preferences
    preferences = Column(JSON, default=dict)
    timezone = Column(String(50), default="Asia/Kolkata")
    language = Column(String(10), default="en")
    
    # Metadata
    metadata = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    roles = relationship("RolePermission", secondary=user_roles_table, back_populates="users")
    keystroke_templates = relationship("KeystrokeTemplate", back_populates="user")
    sessions = relationship("Session", back_populates="user")
    auth_logs = relationship("AuthLog", back_populates="user")
    
    # Indexes
    __table_args__ = (
        Index('idx_user_email_tenant', 'email', 'tenant_id', unique=True),
        Index('idx_user_status', 'status'),
        Index('idx_user_tenant_role', 'tenant_id', 'primary_role'),
    )
    
    def __repr__(self):
        return f"<User {self.email} ({self.id})>"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def to_dict(self, include_sensitive=False):
        data = {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "phone": self.phone,
            "avatar_url": self.avatar_url,
            "status": self.status.value if self.status else None,
            "is_email_verified": self.is_email_verified,
            "primary_role": self.primary_role.value if self.primary_role else None,
            "mfa_enabled": self.mfa_enabled,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "timezone": self.timezone,
            "language": self.language,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
        
        if include_sensitive:
            data["preferences"] = self.preferences
            data["metadata"] = self.metadata
        
        return data
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has specific permission"""
        for role in self.roles:
            if permission in (role.permissions or []):
                return True
        return False
