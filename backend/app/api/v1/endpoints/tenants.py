"""
Tenant Management Endpoints (Super Admin only)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from typing import Optional
import logging

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, UserRole
from app.models.tenant import Tenant, TenantConfig
from app.models.billing import Subscription, Plan

logger = logging.getLogger(__name__)
router = APIRouter()


async def require_super_admin(current_user: User = Depends(get_current_user)):
    """Require super admin role"""
    if current_user.primary_role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required"
        )
    return current_user


@router.get("/")
async def list_tenants(
    status: Optional[str] = None,
    plan: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """List all tenants (Super Admin only)"""
    query = select(Tenant)
    
    if status:
        query = query.where(Tenant.plan_status == status)
    if plan:
        query = query.where(Tenant.plan_id == plan)
    
    # Count total
    count_result = await db.execute(select(func.count(Tenant.id)))
    total = count_result.scalar()
    
    # Get paginated results
    query = query.order_by(desc(Tenant.created_at)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    tenants = result.scalars().all()
    
    return {
        "success": True,
        "tenants": [t.to_dict() for t in tenants],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }


@router.post("/")
async def create_tenant(
    tenant_data: dict,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Create new tenant (Super Admin only)"""
    # Check if slug exists
    result = await db.execute(
        select(Tenant).where(Tenant.slug == tenant_data.get("slug"))
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tenant slug already exists"
        )
    
    # Create tenant
    tenant = Tenant(
        name=tenant_data.get("name"),
        slug=tenant_data.get("slug"),
        email=tenant_data.get("email"),
        domain=f"{tenant_data.get('slug')}.keystrokeauth.com",
        plan_id=tenant_data.get("plan_id"),
        plan_status="trial"
    )
    db.add(tenant)
    await db.flush()
    
    # Create default config
    config = TenantConfig(tenant_id=tenant.id)
    db.add(config)
    
    await db.commit()
    await db.refresh(tenant)
    
    return {
        "success": True,
        "message": "Tenant created successfully",
        "tenant": tenant.to_dict()
    }


@router.get("/{tenant_id}")
async def get_tenant(
    tenant_id: str,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get tenant details"""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found"
        )
    
    # Get user count
    user_count_result = await db.execute(
        select(func.count(User.id)).where(User.tenant_id == tenant_id)
    )
    user_count = user_count_result.scalar()
    
    # Get subscription info
    sub_result = await db.execute(
        select(Subscription).where(
            Subscription.tenant_id == tenant_id
        ).order_by(desc(Subscription.created_at))
    )
    subscription = sub_result.scalar_one_or_none()
    
    return {
        "success": True,
        "tenant": {
            **tenant.to_dict(),
            "user_count": user_count,
            "subscription": subscription.to_dict() if subscription else None
        }
    }


@router.put("/{tenant_id}/status")
async def update_tenant_status(
    tenant_id: str,
    status_data: dict,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update tenant status"""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found"
        )
    
    if "is_active" in status_data:
        tenant.is_active = status_data["is_active"]
    if "plan_status" in status_data:
        tenant.plan_status = status_data["plan_status"]
    
    await db.commit()
    
    return {
        "success": True,
        "message": "Tenant status updated",
        "tenant": tenant.to_dict()
    }


@router.get("/{tenant_id}/usage")
async def get_tenant_usage(
    tenant_id: str,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get tenant usage statistics"""
    # User count
    user_count_result = await db.execute(
        select(func.count(User.id)).where(User.tenant_id == tenant_id)
    )
    user_count = user_count_result.scalar()
    
    # Auth count (would need auth_logs table)
    # For now, return basic stats
    
    return {
        "success": True,
        "usage": {
            "user_count": user_count,
            "auth_count_30d": 0,  # Would calculate from auth_logs
            "storage_used_mb": 0,
            "api_calls_30d": 0
        }
    }
