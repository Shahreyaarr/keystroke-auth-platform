"""
Keystroke Dynamics Models
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


def generate_template_id():
    """Generate unique template ID"""
    return f"ktp_{uuid.uuid4().hex[:12]}"


def generate_session_id():
    """Generate unique session ID"""
    return f"ksn_{uuid.uuid4().hex[:12]}"


class KeystrokeTemplate(Base):
    """User keystroke biometric template"""
    __tablename__ = "keystroke_templates"
    
    id = Column(String(50), primary_key=True, default=generate_template_id)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=False, index=True)
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Template data (encrypted)
    template_data = Column(JSON, nullable=False)  # ML features
    raw_samples = Column(JSON, nullable=True)  # Raw keystroke data for retraining
    
    # Template metadata
    phrase = Column(String(500), nullable=True)  # The phrase used for enrollment
    phrase_hash = Column(String(64), nullable=True)  # SHA-256 hash of phrase
    sample_count = Column(Integer, default=0)  # Number of samples used
    
    # Model info
    model_version = Column(String(20), default="1.0.0")
    algorithm = Column(String(50), default="random_forest")  # random_forest, lstm, etc.
    
    # Performance metrics
    accuracy_score = Column(Float, nullable=True)
    false_accept_rate = Column(Float, nullable=True)
    false_reject_rate = Column(Float, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_primary = Column(Boolean, default=False)  # Primary template for user
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="keystroke_templates")
    
    # Indexes
    __table_args__ = (
        Index('idx_kt_user_active', 'user_id', 'is_active'),
        Index('idx_kt_tenant', 'tenant_id'),
    )
    
    def __repr__(self):
        return f"<KeystrokeTemplate {self.id} for {self.user_id}>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "phrase": self.phrase,
            "sample_count": self.sample_count,
            "algorithm": self.algorithm,
            "accuracy_score": self.accuracy_score,
            "is_active": self.is_active,
            "is_primary": self.is_primary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None
        }


class KeystrokeSession(Base):
    """Keystroke capture session for enrollment/verification"""
    __tablename__ = "keystroke_sessions"
    
    id = Column(String(50), primary_key=True, default=generate_session_id)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=False, index=True)
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False)
    
    # Session type
    session_type = Column(String(20), nullable=False)  # enrollment, verification, continuous
    
    # Session data
    phrase = Column(String(500), nullable=True)
    keystroke_data = Column(JSON, nullable=False)  # Raw keystroke events
    
    # Features extracted
    features = Column(JSON, nullable=True)  # Computed features
    
    # Results (for verification)
    score = Column(Float, nullable=True)
    threshold = Column(Float, nullable=True)
    is_match = Column(Boolean, nullable=True)
    confidence = Column(Float, nullable=True)
    
    # Device info
    device_type = Column(String(50), nullable=True)  # desktop, mobile, tablet
    user_agent = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # Status
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_ks_user_type', 'user_id', 'session_type'),
        Index('idx_ks_status', 'status'),
    )
    
    def __repr__(self):
        return f"<KeystrokeSession {self.id} ({self.session_type})>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "session_type": self.session_type,
            "phrase": self.phrase,
            "score": self.score,
            "is_match": self.is_match,
            "confidence": self.confidence,
            "status": self.status,
            "device_type": self.device_type,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
