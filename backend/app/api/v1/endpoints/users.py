"""
User Management Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from typing import List, Optional
import logging

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, UserStatus, UserRole
from app.models.auth import AuthLog

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/")
async def list_users(
    status: Optional[str] = None,
    role: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List users in tenant (Admin/Manager only)"""
    # Check permissions
    if current_user.primary_role.value not in ["super_admin", "tenant_admin", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    query = select(User).where(User.tenant_id == current_user.tenant_id)
    
    if status:
        query = query.where(User.status == status)
    if role:
        query = query.where(User.primary_role == role)
    if search:
        query = query.where(
            and_(
                User.email.ilike(f"%{search}%"),
                User.first_name.ilike(f"%{search}%"),
                User.last_name.ilike(f"%{search}%")
            )
        )
    
    # Count total
    count_result = await db.execute(select(User).where(User.tenant_id == current_user.tenant_id))
    total = len(count_result.scalars().all())
    
    # Get paginated results
    query = query.order_by(desc(User.created_at)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    users = result.scalars().all()
    
    return {
        "success": True,
        "users": [u.to_dict() for u in users],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }


@router.get("/{user_id}")
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user details"""
    # Users can view their own profile, admins can view anyone in tenant
    if current_user.id != user_id and current_user.primary_role.value not in ["super_admin", "tenant_admin", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    result = await db.execute(
        select(User).where(
            and_(
                User.id == user_id,
                User.tenant_id == current_user.tenant_id
            )
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "success": True,
        "user": user.to_dict(include_sensitive=current_user.id == user_id)
    }


@router.put("/{user_id}")
async def update_user(
    user_id: str,
    user_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user"""
    # Users can update their own profile, admins can update anyone in tenant
    if current_user.id != user_id and current_user.primary_role.value not in ["super_admin", "tenant_admin", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    result = await db.execute(
        select(User).where(
            and_(
                User.id == user_id,
                User.tenant_id == current_user.tenant_id
            )
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update allowed fields
    allowed_fields = ["first_name", "last_name", "phone", "timezone", "language", "preferences"]
    for field in allowed_fields:
        if field in user_data:
            setattr(user, field, user_data[field])
    
    # Only admins can update role and status
    if current_user.primary_role.value in ["super_admin", "tenant_admin"]:
        if "primary_role" in user_data:
            user.primary_role = user_data["primary_role"]
        if "status" in user_data:
            user.status = user_data["status"]
    
    await db.commit()
    await db.refresh(user)
    
    return {
        "success": True,
        "message": "User updated successfully",
        "user": user.to_dict()
    }


@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete (deactivate) user"""
    if current_user.primary_role.value not in ["super_admin", "tenant_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    result = await db.execute(
        select(User).where(
            and_(
                User.id == user_id,
                User.tenant_id == current_user.tenant_id
            )
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Soft delete
    user.status = UserStatus.DELETED
    user.deleted_at = datetime.utcnow()
    
    await db.commit()
    
    return {
        "success": True,
        "message": "User deleted successfully"
    }


@router.get("/{user_id}/activity")
async def get_user_activity(
    user_id: str,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user activity log"""
    if current_user.id != user_id and current_user.primary_role.value not in ["super_admin", "tenant_admin", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    result = await db.execute(
        select(AuthLog).where(
            and_(
                AuthLog.user_id == user_id,
                AuthLog.tenant_id == current_user.tenant_id
            )
        ).order_by(desc(AuthLog.created_at)).limit(limit)
    )
    logs = result.scalars().all()
    
    return {
        "success": True,
        "activities": [log.to_dict() for log in logs]
    }


from datetime import datetime
