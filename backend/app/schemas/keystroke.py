"""
Keystroke Dynamics Schemas
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class KeystrokeEvent(BaseModel):
    """Single keystroke event"""
    key: str
    timestamp: float
    type: str = Field(..., pattern="^(keydown|keyup)$")
    pressure: Optional[float] = None
    touchSize: Optional[float] = None


class KeystrokeSample(BaseModel):
    """Sample of keystroke events"""
    events: List[KeystrokeEvent]
    phrase: Optional[str] = None


class EnrollRequest(BaseModel):
    """Request to enroll keystroke pattern"""
    samples: List[KeystrokeSample] = Field(..., min_length=3)
    phrase: Optional[str] = None


class EnrollResponse(BaseModel):
    """Response from enrollment"""
    success: bool
    message: str
    template_id: Optional[str] = None
    sample_count: Optional[int] = None
    features_count: Optional[int] = None


class VerifyRequest(BaseModel):
    """Request to verify keystroke pattern"""
    events: List[KeystrokeEvent]
    phrase: Optional[str] = None
    threshold: Optional[float] = Field(default=0.75, ge=0.0, le=1.0)


class VerifyResponse(BaseModel):
    """Response from verification"""
    success: bool
    is_match: Optional[bool] = None
    score: Optional[float] = None
    threshold: Optional[float] = None
    confidence: Optional[float] = None
    risk_score: Optional[float] = None
    message: str


class TemplateResponse(BaseModel):
    """Response with template information"""
    success: bool
    has_template: bool
    message: Optional[str] = None
    template_id: Optional[str] = None
    sample_count: Optional[int] = None
    phrase_preview: Optional[str] = None
    algorithm: Optional[str] = None
    accuracy_score: Optional[float] = None
    created_at: Optional[str] = None
    last_used_at: Optional[str] = None


class UpdateTemplateRequest(BaseModel):
    """Request to update template"""
    events: List[KeystrokeEvent]


class SessionResponse(BaseModel):
    """Keystroke session response"""
    id: str
    session_type: str
    phrase: Optional[str] = None
    score: Optional[float] = None
    is_match: Optional[bool] = None
    confidence: Optional[float] = None
    status: str
    device_type: Optional[str] = None
    created_at: str
