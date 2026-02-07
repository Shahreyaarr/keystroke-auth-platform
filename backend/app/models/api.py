"""
API Keys and Webhooks Models
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, ForeignKey, Enum, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum
import uuid


def generate_api_key():
    """Generate unique API key"""
    return f"ks_{uuid.uuid4().hex[:32]}"


def generate_webhook_id():
    """Generate unique webhook ID"""
    return f"whk_{uuid.uuid4().hex[:12]}"


class APIKeyScope(str, enum.Enum):
    """API key scopes"""
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


class APIKey(Base):
    """API Keys for developer access"""
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(255), unique=True, nullable=False, default=generate_api_key, index=True)
    
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=True)
    
    # Info
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Scope
    scope = Column(Enum(APIKeyScope), default=APIKeyScope.READ)
    permissions = Column(JSON, default=list)
    
    # Rate limiting
    rate_limit = Column(Integer, default=100)  # requests per minute
    
    # Usage tracking
    usage_count = Column(Integer, default=0)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Expiration
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    revoked_by = Column(String(50), nullable=True)
    revoke_reason = Column(Text, nullable=True)
    
    # Relationships
    tenant = relationship("APIKey", back_populates="api_keys")
    
    def __repr__(self):
        return f"<APIKey {self.name}>"
    
    def to_dict(self, include_key=False):
        data = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "scope": self.scope.value if self.scope else None,
            "permissions": self.permissions,
            "rate_limit": self.rate_limit,
            "usage_count": self.usage_count,
            "is_active": self.is_active,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
        
        if include_key:
            data["key"] = self.key
        else:
            data["key_preview"] = f"{self.key[:8]}...{self.key[-4:]}"
        
        return data


class WebhookEvent(str, enum.Enum):
    """Webhook event types"""
    # Authentication events
    AUTH_SUCCESS = "auth.success"
    AUTH_FAILURE = "auth.failure"
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    
    # Keystroke events
    KEYSTROKE_ENROLLED = "keystroke.enrolled"
    KEYSTROKE_VERIFIED = "keystroke.verified"
    KEYSTROKE_FAILED = "keystroke.failed"
    
    # Security events
    SECURITY_ALERT = "security.alert"
    SUSPICIOUS_ACTIVITY = "security.suspicious_activity"
    
    # Billing events
    SUBSCRIPTION_CREATED = "subscription.created"
    SUBSCRIPTION_CANCELLED = "subscription.cancelled"
    INVOICE_GENERATED = "invoice.generated"
    INVOICE_PAID = "invoice.paid"
    PAYMENT_FAILED = "payment.failed"


class WebhookStatus(str, enum.Enum):
    """Webhook status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"


class Webhook(Base):
    """Webhook endpoints"""
    __tablename__ = "webhooks"
    
    id = Column(String(50), primary_key=True, default=generate_webhook_id)
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Configuration
    url = Column(String(500), nullable=False)
    description = Column(String(255), nullable=True)
    
    # Events
    events = Column(JSON, default=list)  # List of event types to subscribe to
    
    # Security
    secret = Column(String(255), nullable=True)  # For HMAC signature
    
    # Status
    status = Column(Enum(WebhookStatus), default=WebhookStatus.ACTIVE)
    
    # Delivery tracking
    last_delivered_at = Column(DateTime(timezone=True), nullable=True)
    last_delivery_status = Column(String(20), nullable=True)
    delivery_attempts = Column(Integer, default=0)
    failed_attempts = Column(Integer, default=0)
    
    # Retry configuration
    retry_count = Column(Integer, default=3)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    tenant = relationship("Tenant", back_populates="webhooks")
    deliveries = relationship("WebhookDelivery", back_populates="webhook")
    
    def __repr__(self):
        return f"<Webhook {self.url}>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "url": self.url,
            "description": self.description,
            "events": self.events,
            "status": self.status.value if self.status else None,
            "last_delivered_at": self.last_delivered_at.isoformat() if self.last_delivered_at else None,
            "last_delivery_status": self.last_delivery_status,
            "delivery_attempts": self.delivery_attempts,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class WebhookDelivery(Base):
    """Webhook delivery attempts"""
    __tablename__ = "webhook_deliveries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    webhook_id = Column(String(50), ForeignKey("webhooks.id"), nullable=False, index=True)
    
    # Event details
    event_type = Column(String(100), nullable=False)
    event_id = Column(String(50), nullable=False)
    payload = Column(JSON, nullable=False)
    
    # Delivery details
    attempt_number = Column(Integer, default=1)
    
    # Request
    request_headers = Column(JSON, nullable=True)
    request_body = Column(Text, nullable=True)
    
    # Response
    response_status = Column(Integer, nullable=True)
    response_headers = Column(JSON, nullable=True)
    response_body = Column(Text, nullable=True)
    
    # Result
    success = Column(Boolean, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timing
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Integer, nullable=True)
    
    # Relationships
    webhook = relationship("Webhook", back_populates="deliveries")
    
    def __repr__(self):
        return f"<WebhookDelivery {self.event_type} - {self.success}>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "event_type": self.event_type,
            "event_id": self.event_id,
            "attempt_number": self.attempt_number,
            "response_status": self.response_status,
            "success": self.success,
            "duration_ms": self.duration_ms,
            "started_at": self.started_at.isoformat() if self.started_at else None
        }
