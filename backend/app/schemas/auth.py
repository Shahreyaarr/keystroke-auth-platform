"""
Authentication Schemas
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, Any
from datetime import datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    tenant_id: str
    mfa_code: Optional[str] = None


class LoginResponse(BaseModel):
    success: bool
    message: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: Optional[str] = "bearer"
    expires_in: Optional[int] = None
    requires_mfa: bool = False
    temp_token: Optional[str] = None
    user: Optional[Dict[str, Any]] = None


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    tenant_id: str
    first_name: str
    last_name: str
    username: Optional[str] = None
    phone: Optional[str] = None


class RegisterResponse(BaseModel):
    success: bool
    message: str
    user_id: Optional[str] = None
    email: Optional[str] = None


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    success: bool
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class PasswordResetRequest(BaseModel):
    email: EmailStr
    tenant_id: str


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)


class MFARequest(BaseModel):
    temp_token: str
    mfa_code: str


class MFAResponse(BaseModel):
    success: bool
    message: str
    backup_codes: Optional[list] = None


class UserResponse(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    full_name: str
    role: str
    status: str
    is_email_verified: bool
    mfa_enabled: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
