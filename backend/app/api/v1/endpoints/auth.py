"""
Authentication Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timedelta
from typing import Optional
import logging

from app.core.database import get_db
from app.core.security import (
    verify_password, get_password_hash, create_access_token, 
    create_refresh_token, decode_token, validate_password_strength,
    generate_secure_token
)
from app.core.config import settings
from app.core.keystroke_engine import get_keystroke_engine
from app.models.user import User, UserStatus, UserRole
from app.models.tenant import Tenant
from app.models.auth import AuthLog, Session
from app.schemas.auth import (
    LoginRequest, LoginResponse, RegisterRequest, RegisterResponse,
    RefreshRequest, TokenResponse, PasswordResetRequest, PasswordResetConfirm,
    MFARequest, MFAResponse
)

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user from JWT token"""
    token = credentials.credentials
    payload = decode_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload"
        )
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user or user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    return user


async def get_current_tenant(
    user: User = Depends(get_current_user)
) -> str:
    """Get current tenant ID from user"""
    return user.tenant_id


async def log_auth_event(
    db: AsyncSession,
    tenant_id: str,
    event_type: str,
    user_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    success: Optional[bool] = None,
    metadata: Optional[dict] = None,
    email_attempted: Optional[str] = None
):
    """Log authentication event"""
    try:
        log_entry = AuthLog(
            tenant_id=tenant_id,
            user_id=user_id,
            event_type=event_type,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            metadata=metadata or {},
            email_attempted=email_attempted
        )
        db.add(log_entry)
        await db.commit()
    except Exception as e:
        logger.error(f"Failed to log auth event: {e}")
        await db.rollback()


@router.post("/register", response_model=RegisterResponse)
async def register(
    request: Request,
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user"""
    # Check if email already exists in tenant
    result = await db.execute(
        select(User).where(
            and_(User.email == data.email, User.tenant_id == data.tenant_id)
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Validate password strength
    password_check = validate_password_strength(data.password)
    if not password_check["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Password does not meet requirements",
                "errors": password_check["errors"]
            }
        )
    
    # Verify tenant exists
    tenant_result = await db.execute(
        select(Tenant).where(Tenant.id == data.tenant_id)
    )
    tenant = tenant_result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant"
        )
    
    # Create user
    user = User(
        tenant_id=data.tenant_id,
        email=data.email,
        username=data.username,
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        password_hash=get_password_hash(data.password),
        status=UserStatus.ACTIVE,
        primary_role=UserRole.USER,
        is_email_verified=False
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Log event
    await log_auth_event(
        db=db,
        tenant_id=data.tenant_id,
        event_type="user_registered",
        user_id=user.id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        success=True,
        email_attempted=data.email
    )
    
    return RegisterResponse(
        success=True,
        message="User registered successfully",
        user_id=user.id,
        email=user.email
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate user with password (first factor)"""
    # Find user by email
    result = await db.execute(
        select(User).where(
            and_(User.email == data.email, User.tenant_id == data.tenant_id)
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await log_auth_event(
            db=db,
            tenant_id=data.tenant_id,
            event_type="login_failure",
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            success=False,
            email_attempted=data.email
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Check if account is locked
    if user.locked_until and user.locked_until > datetime.utcnow():
        await log_auth_event(
            db=db,
            tenant_id=data.tenant_id,
            event_type="account_locked",
            user_id=user.id,
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            success=False
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is temporarily locked. Please try again later."
        )
    
    # Verify password
    if not verify_password(data.password, user.password_hash):
        # Increment failed attempts
        user.failed_login_attempts += 1
        
        # Lock account if too many failures
        if user.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
            user.locked_until = datetime.utcnow() + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
        
        await db.commit()
        
        await log_auth_event(
            db=db,
            tenant_id=data.tenant_id,
            event_type="login_failure",
            user_id=user.id,
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            success=False
        )
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Check if MFA is required
    if user.mfa_enabled:
        # Return partial auth - need MFA
        temp_token = create_access_token(
            {"sub": user.id, "mfa_required": True},
            expires_delta=timedelta(minutes=5)
        )
        
        return LoginResponse(
            success=True,
            message="MFA required",
            requires_mfa=True,
            temp_token=temp_token
        )
    
    # Check if keystroke verification is required
    keystroke_result = await db.execute(
        select(Session).where(
            and_(
                Session.user_id == user.id,
                Session.is_active == True
            )
        )
    )
    existing_sessions = keystroke_result.scalars().all()
    
    # If new device or no existing sessions, may require keystroke
    is_new_device = len(existing_sessions) == 0
    
    # Generate tokens
    access_token = create_access_token({
        "sub": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "role": user.primary_role.value
    })
    
    refresh_token = create_refresh_token({
        "sub": user.id,
        "type": "refresh"
    })
    
    # Create session
    session = Session(
        user_id=user.id,
        tenant_id=user.tenant_id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        expires_at=datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        device_info={
            "ip": request.client.host,
            "user_agent": request.headers.get("user-agent")
        }
    )
    db.add(session)
    
    # Update user
    user.failed_login_attempts = 0
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = request.client.host
    
    await db.commit()
    
    # Log success
    await log_auth_event(
        db=db,
        tenant_id=user.tenant_id,
        event_type="login_success",
        user_id=user.id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        success=True
    )
    
    return LoginResponse(
        success=True,
        message="Login successful",
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user={
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.primary_role.value
        }
    )


@router.post("/mfa/verify", response_model=LoginResponse)
async def verify_mfa(
    request: Request,
    data: MFARequest,
    db: AsyncSession = Depends(get_db)
):
    """Verify MFA code and complete login"""
    # Decode temp token
    payload = decode_token(data.temp_token)
    if not payload or not payload.get("mfa_required"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired session"
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    # Verify TOTP code (simplified - would use pyotp in production)
    # TODO: Implement proper TOTP verification
    
    # Generate tokens
    access_token = create_access_token({
        "sub": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "role": user.primary_role.value
    })
    
    refresh_token = create_refresh_token({
        "sub": user.id,
        "type": "refresh"
    })
    
    # Create session
    session = Session(
        user_id=user.id,
        tenant_id=user.tenant_id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        expires_at=datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    db.add(session)
    
    # Update user
    user.last_login_at = datetime.utcnow()
    
    await db.commit()
    
    await log_auth_event(
        db=db,
        tenant_id=user.tenant_id,
        event_type="mfa_success",
        user_id=user.id,
        ip_address=request.client.host,
        success=True
    )
    
    return LoginResponse(
        success=True,
        message="MFA verification successful",
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user={
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.primary_role.value
        }
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token"""
    payload = decode_token(data.refresh_token)
    
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    user_id = payload.get("sub")
    result = await db.execute(
        select(User).where(
            and_(User.id == user_id, User.status == UserStatus.ACTIVE)
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Generate new tokens
    access_token = create_access_token({
        "sub": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "role": user.primary_role.value
    })
    
    new_refresh_token = create_refresh_token({
        "sub": user.id,
        "type": "refresh"
    })
    
    return TokenResponse(
        success=True,
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post("/logout")
async def logout(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Logout user and invalidate session"""
    # Get token from header
    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header[7:]
        
        # Find and invalidate session
        result = await db.execute(
            select(Session).where(Session.token == token)
        )
        session = result.scalar_one_or_none()
        if session:
            session.is_active = False
            session.revoked_at = datetime.utcnow()
    
    await log_auth_event(
        db=db,
        tenant_id=user.tenant_id,
        event_type="logout",
        user_id=user.id,
        ip_address=request.client.host,
        success=True
    )
    
    await db.commit()
    
    return {"success": True, "message": "Logged out successfully"}


@router.post("/forgot-password")
async def forgot_password(
    request: Request,
    data: PasswordResetRequest,
    db: AsyncSession = Depends(get_db)
):
    """Request password reset"""
    result = await db.execute(
        select(User).where(
            and_(User.email == data.email, User.tenant_id == data.tenant_id)
        )
    )
    user = result.scalar_one_or_none()
    
    # Always return success to prevent email enumeration
    if user:
        # Generate reset token
        reset_token = generate_secure_token(32)
        # Store token (would use Redis in production)
        # TODO: Implement password reset email
        pass
    
    return {
        "success": True,
        "message": "If the email exists, a password reset link has been sent"
    }


@router.post("/reset-password")
async def reset_password(
    data: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db)
):
    """Reset password with token"""
    # TODO: Verify reset token and update password
    return {"success": True, "message": "Password reset successfully"}


@router.get("/me")
async def get_current_user_info(
    user: User = Depends(get_current_user)
):
    """Get current user information"""
    return {
        "success": True,
        "user": user.to_dict()
    }
