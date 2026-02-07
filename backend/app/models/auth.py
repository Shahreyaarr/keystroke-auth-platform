"""
Authentication and Security Models
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, ForeignKey, Enum, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum
import uuid


def generate_session_token():
    """Generate unique session token"""
    return f"sess_{uuid.uuid4().hex}"


def generate_event_id():
    """Generate unique event ID"""
    return f"evt_{uuid.uuid4().hex[:16]}"


class AuthEventType(str, enum.Enum):
    """Authentication event types"""
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    LOGOUT = "logout"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"
    MFA_ENABLED = "mfa_enabled"
    MFA_DISABLED = "mfa_disabled"
    MFA_CHALLENGE = "mfa_challenge"
    MFA_SUCCESS = "mfa_success"
    MFA_FAILURE = "mfa_failure"
    ACCOUNT_LOCKED = "account_locked"
    ACCOUNT_UNLOCKED = "account_unlocked"
    SESSION_EXPIRED = "session_expired"
    TOKEN_REFRESH = "token_refresh"


class Session(Base):
    """User session model"""
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    token = Column(String(255), unique=True, nullable=False, default=generate_session_token, index=True)
    
    user_id = Column(String(50), ForeignKey("users.id"), nullable=False, index=True)
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False)
    
    # Session info
    device_info = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_valid = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    last_activity_at = Column(DateTime(timezone=True), server_default=func.now())
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
    # Indexes
    __table_args__ = (
        Index('idx_session_user_active', 'user_id', 'is_active'),
        Index('idx_session_expires', 'expires_at'),
    )
    
    def __repr__(self):
        return f"<Session {self.token[:20]}...>"
    
    def to_dict(self):
        return {
            "token": self.token[:20] + "...",
            "device_info": self.device_info,
            "ip_address": self.ip_address,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "last_activity_at": self.last_activity_at.isoformat() if self.last_activity_at else None
        }


class AuthLog(Base):
    """Authentication audit log"""
    __tablename__ = "auth_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(50), unique=True, nullable=False, default=generate_event_id)
    
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=True, index=True)
    
    # Event details
    event_type = Column(String(50), nullable=False, index=True)
    event_category = Column(String(50), nullable=True)  # auth, security, system
    
    # Request info
    ip_address = Column(String(45), nullable=True, index=True)
    user_agent = Column(Text, nullable=True)
    request_path = Column(String(500), nullable=True)
    request_method = Column(String(10), nullable=True)
    
    # Auth details
    email_attempted = Column(String(255), nullable=True)
    auth_method = Column(String(50), nullable=True)  # password, keystroke, mfa
    success = Column(Boolean, nullable=True)
    
    # Additional data
    metadata = Column(JSON, nullable=True)
    error_code = Column(String(50), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Risk assessment
    risk_score = Column(Float, nullable=True)
    risk_factors = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    tenant = relationship("Tenant", back_populates="auth_logs")
    user = relationship("User", back_populates="auth_logs")
    
    # Indexes
    __table_args__ = (
        Index('idx_authlog_tenant_time', 'tenant_id', 'created_at'),
        Index('idx_authlog_user_time', 'user_id', 'created_at'),
        Index('idx_authlog_event_type', 'event_type'),
        Index('idx_authlog_ip', 'ip_address'),
    )
    
    def __repr__(self):
        return f"<AuthLog {self.event_type} ({self.event_id})>"
    
    def to_dict(self):
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "event_category": self.event_category,
            "user_id": self.user_id,
            "ip_address": self.ip_address,
            "auth_method": self.auth_method,
            "success": self.success,
            "risk_score": self.risk_score,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class SecurityEvent(Base):
    """Security events and alerts"""
    __tablename__ = "security_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(50), unique=True, nullable=False, default=generate_event_id)
    
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=True, index=True)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=True, index=True)
    
    # Event classification
    severity = Column(String(20), nullable=False, index=True)  # low, medium, high, critical
    category = Column(String(50), nullable=False)  # brute_force, anomaly, intrusion, etc.
    event_type = Column(String(50), nullable=False)
    
    # Description
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Source
    source_ip = Column(String(45), nullable=True)
    source_country = Column(String(100), nullable=True)
    source_city = Column(String(100), nullable=True)
    
    # Details
    details = Column(JSON, nullable=True)
    indicators = Column(JSON, nullable=True)  # IOCs
    
    # Status
    status = Column(String(20), default="open")  # open, investigating, resolved, false_positive
    assigned_to = Column(String(50), nullable=True)
    resolution = Column(Text, nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_security_tenant_severity', 'tenant_id', 'severity'),
        Index('idx_security_status', 'status'),
        Index('idx_security_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<SecurityEvent {self.event_type} ({self.severity})>"
    
    def to_dict(self):
        return {
            "event_id": self.event_id,
            "severity": self.severity,
            "category": self.category,
            "event_type": self.event_type,
            "title": self.title,
            "description": self.description,
            "source_ip": self.source_ip,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
