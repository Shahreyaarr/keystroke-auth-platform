"""
Tenant Model - Multi-tenancy core
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


def generate_tenant_id():
    """Generate unique tenant ID"""
    return f"tnt_{uuid.uuid4().hex[:12]}"


class Tenant(Base):
    """Tenant/Organization model"""
    __tablename__ = "tenants"
    
    id = Column(String(50), primary_key=True, default=generate_tenant_id)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    domain = Column(String(255), unique=True, nullable=True)
    custom_domain = Column(String(255), unique=True, nullable=True)
    
    # Contact
    email = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    
    # Billing
    billing_email = Column(String(255), nullable=True)
    billing_address = Column(Text, nullable=True)
    gst_number = Column(String(50), nullable=True)  # For Indian businesses
    
    # Plan
    plan_id = Column(String(50), ForeignKey("plans.id"), nullable=True)
    plan_status = Column(String(20), default="trial")  # trial, active, suspended, cancelled
    trial_ends_at = Column(DateTime(timezone=True), nullable=True)
    
    # Settings
    settings = Column(JSON, default=dict)
    features = Column(JSON, default=dict)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    config = relationship("TenantConfig", back_populates="tenant", uselist=False)
    users = relationship("User", back_populates="tenant")
    subscriptions = relationship("Subscription", back_populates="tenant")
    api_keys = relationship("APIKey", back_populates="tenant")
    webhooks = relationship("Webhook", back_populates="tenant")
    auth_logs = relationship("AuthLog", back_populates="tenant")
    
    # Indexes
    __table_args__ = (
        Index('idx_tenant_slug', 'slug'),
        Index('idx_tenant_domain', 'domain'),
        Index('idx_tenant_status', 'is_active', 'plan_status'),
    )
    
    def __repr__(self):
        return f"<Tenant {self.name} ({self.id})>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "domain": self.domain,
            "email": self.email,
            "plan_status": self.plan_status,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class TenantConfig(Base):
    """Tenant configuration for white-labeling"""
    __tablename__ = "tenant_configs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, unique=True)
    
    # Branding
    logo_url = Column(String(500), nullable=True)
    favicon_url = Column(String(500), nullable=True)
    primary_color = Column(String(7), default="#1976d2")  # Hex color
    secondary_color = Column(String(7), default="#dc004e")
    accent_color = Column(String(7), default="#4caf50")
    
    # Typography
    font_family = Column(String(100), default="Inter")
    
    # Custom CSS
    custom_css = Column(Text, nullable=True)
    
    # Email Templates
    email_header = Column(Text, nullable=True)
    email_footer = Column(Text, nullable=True)
    email_from_name = Column(String(100), nullable=True)
    email_from_address = Column(String(255), nullable=True)
    
    # Login Page
    login_background_url = Column(String(500), nullable=True)
    login_title = Column(String(200), default="Sign In")
    login_subtitle = Column(String(500), nullable=True)
    show_powered_by = Column(Boolean, default=True)
    
    # Features
    features_enabled = Column(JSON, default=dict)
    
    # Security
    mfa_required = Column(Boolean, default=False)
    mfa_methods = Column(JSON, default=list)  # ["totp", "sms", "email"]
    session_timeout_minutes = Column(Integer, default=30)
    password_policy = Column(JSON, default=dict)
    
    # Keystroke Settings
    keystroke_threshold = Column(Float, default=0.75)
    keystroke_enrollment_samples = Column(Integer, default=5)
    continuous_auth_enabled = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    tenant = relationship("Tenant", back_populates="config")
    
    def __repr__(self):
        return f"<TenantConfig {self.tenant_id}>"
    
    def to_dict(self):
        return {
            "primary_color": self.primary_color,
            "secondary_color": self.secondary_color,
            "accent_color": self.accent_color,
            "font_family": self.font_family,
            "logo_url": self.logo_url,
            "login_title": self.login_title,
            "mfa_required": self.mfa_required,
            "keystroke_threshold": self.keystroke_threshold
        }
