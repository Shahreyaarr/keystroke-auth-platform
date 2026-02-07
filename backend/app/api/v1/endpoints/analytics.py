"""
Analytics & Reporting Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, cast, Date
from typing import Optional
from datetime import datetime, timedelta
import logging

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, UserRole
from app.models.auth import AuthLog
from app.models.keystroke import KeystrokeSession

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/dashboard")
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard analytics"""
    tenant_id = current_user.tenant_id
    
    # User statistics
    user_result = await db.execute(
        select(func.count(User.id)).where(User.tenant_id == tenant_id)
    )
    total_users = user_result.scalar()
    
    active_result = await db.execute(
        select(func.count(User.id)).where(
            and_(User.tenant_id == tenant_id, User.status == "active")
        )
    )
    active_users = active_result.scalar()
    
    # Recent authentications (last 24 hours)
    yesterday = datetime.utcnow() - timedelta(hours=24)
    auth_result = await db.execute(
        select(func.count(AuthLog.id)).where(
            and_(
                AuthLog.tenant_id == tenant_id,
                AuthLog.event_type == "login_success",
                AuthLog.created_at >= yesterday
            )
        )
    )
    recent_auths = auth_result.scalar()
    
    # Failed authentications
    failed_result = await db.execute(
        select(func.count(AuthLog.id)).where(
            and_(
                AuthLog.tenant_id == tenant_id,
                AuthLog.event_type == "login_failure",
                AuthLog.created_at >= yesterday
            )
        )
    )
    failed_auths = failed_result.scalar()
    
    # Keystroke verifications
    ks_result = await db.execute(
        select(func.count(KeystrokeSession.id)).where(
            and_(
                KeystrokeSession.tenant_id == tenant_id,
                KeystrokeSession.session_type == "verification",
                KeystrokeSession.created_at >= yesterday
            )
        )
    )
    ks_verifications = ks_result.scalar()
    
    # Success rate
    total_attempts = recent_auths + failed_auths
    success_rate = (recent_auths / total_attempts * 100) if total_attempts > 0 else 0
    
    return {
        "success": True,
        "dashboard": {
            "users": {
                "total": total_users,
                "active": active_users,
                "new_this_week": 0  # Would calculate
            },
            "authentication": {
                "total_24h": recent_auths,
                "failed_24h": failed_auths,
                "success_rate": round(success_rate, 2),
                "keystroke_verifications_24h": ks_verifications
            },
            "security": {
                "suspicious_events_24h": 0,
                "blocked_attempts_24h": 0,
                "risk_score": "low"
            }
        }
    }


@router.get("/auth-trends")
async def get_auth_trends(
    days: int = Query(7, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get authentication trends over time"""
    tenant_id = current_user.tenant_id
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get daily auth counts
    result = await db.execute(
        select(
            cast(AuthLog.created_at, Date).label("date"),
            func.count(AuthLog.id).label("count"),
            AuthLog.event_type
        ).where(
            and_(
                AuthLog.tenant_id == tenant_id,
                AuthLog.created_at >= start_date
            )
        ).group_by(
            cast(AuthLog.created_at, Date),
            AuthLog.event_type
        ).order_by("date")
    )
    
    trends = result.all()
    
    # Format for chart
    data_by_date = {}
    for row in trends:
        date_str = row.date.isoformat()
        if date_str not in data_by_date:
            data_by_date[date_str] = {"date": date_str, "success": 0, "failure": 0}
        
        if row.event_type == "login_success":
            data_by_date[date_str]["success"] = row.count
        elif row.event_type == "login_failure":
            data_by_date[date_str]["failure"] = row.count
    
    return {
        "success": True,
        "trends": list(data_by_date.values())
    }


@router.get("/fraud-attempts")
async def get_fraud_attempts(
    days: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get fraud/suspicious activity reports"""
    tenant_id = current_user.tenant_id
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get failed login attempts by IP
    result = await db.execute(
        select(
            AuthLog.ip_address,
            func.count(AuthLog.id).label("attempts"),
            func.max(AuthLog.created_at).label("last_attempt")
        ).where(
            and_(
                AuthLog.tenant_id == tenant_id,
                AuthLog.event_type == "login_failure",
                AuthLog.created_at >= start_date
            )
        ).group_by(AuthLog.ip_address)
        .having(func.count(AuthLog.id) >= 5)
        .order_by(desc("attempts"))
    )
    
    suspicious_ips = result.all()
    
    return {
        "success": True,
        "fraud_attempts": [
            {
                "ip": row.ip_address,
                "failed_attempts": row.attempts,
                "last_attempt": row.last_attempt.isoformat() if row.last_attempt else None
            }
            for row in suspicious_ips
        ]
    }


@router.get("/export")
async def export_analytics(
    report_type: str = Query("users", pattern="^(users|auth|security)$"),
    format: str = Query("json", pattern="^(json|csv)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Export analytics data"""
    # Check permissions
    if current_user.primary_role.value not in ["super_admin", "tenant_admin", "manager"]:
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions"
        )
    
    tenant_id = current_user.tenant_id
    
    if report_type == "users":
        result = await db.execute(
            select(User).where(User.tenant_id == tenant_id)
        )
        users = result.scalars().all()
        data = [u.to_dict() for u in users]
    elif report_type == "auth":
        result = await db.execute(
            select(AuthLog).where(AuthLog.tenant_id == tenant_id)
                .order_by(desc(AuthLog.created_at))
                .limit(1000)
        )
        logs = result.scalars().all()
        data = [log.to_dict() for log in logs]
    else:
        data = []
    
    return {
        "success": True,
        "report_type": report_type,
        "format": format,
        "data": data,
        "generated_at": datetime.utcnow().isoformat()
    }
