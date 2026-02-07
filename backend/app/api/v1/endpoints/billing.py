"""
Billing & Subscription Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional
import logging

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.billing import Plan, Subscription, Invoice, Payment

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/plans")
async def list_plans(
    db: AsyncSession = Depends(get_db)
):
    """List all available subscription plans"""
    result = await db.execute(
        select(Plan).where(Plan.is_active == True, Plan.is_public == True)
            .order_by(Plan.sort_order)
    )
    plans = result.scalars().all()
    
    return {
        "success": True,
        "plans": [p.to_dict() for p in plans]
    }


@router.get("/subscription")
async def get_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's tenant subscription"""
    result = await db.execute(
        select(Subscription).where(
            Subscription.tenant_id == current_user.tenant_id
        ).order_by(desc(Subscription.created_at))
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        return {
            "success": True,
            "has_subscription": False,
            "message": "No active subscription"
        }
    
    return {
        "success": True,
        "has_subscription": True,
        "subscription": subscription.to_dict()
    }


@router.post("/subscribe")
async def create_subscription(
    plan_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new subscription"""
    # Verify plan exists
    plan_result = await db.execute(
        select(Plan).where(Plan.id == plan_data.get("plan_id"))
    )
    plan = plan_result.scalar_one_or_none()
    
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid plan"
        )
    
    # Check if already subscribed
    existing_result = await db.execute(
        select(Subscription).where(
            Subscription.tenant_id == current_user.tenant_id
        )
    )
    existing = existing_result.scalar_one_or_none()
    
    if existing:
        # Update existing subscription
        existing.plan_id = plan.id
        existing.status = "active"
        await db.commit()
        
        return {
            "success": True,
            "message": "Subscription updated successfully",
            "subscription": existing.to_dict()
        }
    
    # Create new subscription
    from datetime import datetime, timedelta
    
    subscription = Subscription(
        tenant_id=current_user.tenant_id,
        plan_id=plan.id,
        status="trial",
        trial_started_at=datetime.utcnow(),
        trial_ends_at=datetime.utcnow() + timedelta(days=plan.trial_days)
    )
    db.add(subscription)
    await db.commit()
    await db.refresh(subscription)
    
    return {
        "success": True,
        "message": "Subscription created successfully",
        "subscription": subscription.to_dict()
    }


@router.get("/invoices")
async def list_invoices(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List invoices for tenant"""
    result = await db.execute(
        select(Invoice).where(
            Invoice.tenant_id == current_user.tenant_id
        ).order_by(desc(Invoice.created_at))
    )
    invoices = result.scalars().all()
    
    return {
        "success": True,
        "invoices": [inv.to_dict() for inv in invoices]
    }


@router.get("/usage")
async def get_usage(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current usage statistics"""
    # Get subscription
    sub_result = await db.execute(
        select(Subscription).where(
            Subscription.tenant_id == current_user.tenant_id
        )
    )
    subscription = sub_result.scalar_one_or_none()
    
    if not subscription:
        return {
            "success": True,
            "usage": {
                "users": 0,
                "authentications": 0,
                "storage": 0
            },
            "limits": {
                "users": 10,
                "authentications": 1000,
                "storage": 1
            }
        }
    
    # Get plan limits
    plan_result = await db.execute(
        select(Plan).where(Plan.id == subscription.plan_id)
    )
    plan = plan_result.scalar_one_or_none()
    
    limits = plan.limits if plan else {}
    usage = subscription.usage_this_period or {}
    
    return {
        "success": True,
        "usage": usage,
        "limits": limits,
        "plan": plan.name if plan else "Free"
    }
