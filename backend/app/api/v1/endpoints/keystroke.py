"""
Keystroke Dynamics Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from typing import List, Optional
import logging

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.keystroke_engine import get_keystroke_engine
from app.models.user import User
from app.models.keystroke import KeystrokeTemplate, KeystrokeSession
from app.schemas.keystroke import (
    EnrollRequest, EnrollResponse,
    VerifyRequest, VerifyResponse,
    TemplateResponse, UpdateTemplateRequest
)

logger = logging.getLogger(__name__)
router = APIRouter()
keystroke_engine = get_keystroke_engine()


@router.post("/enroll", response_model=EnrollResponse)
async def enroll_keystroke(
    request: Request,
    data: EnrollRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Enroll user's keystroke pattern
    Requires multiple samples of the same phrase
    """
    # Validate samples
    if len(data.samples) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 3 samples required for enrollment"
        )
    
    try:
        # Create template from samples
        template_data = keystroke_engine.create_template(
            samples=[s.events for s in data.samples]
        )
        
        # Check if user already has a template
        result = await db.execute(
            select(KeystrokeTemplate).where(
                and_(
                    KeystrokeTemplate.user_id == user.id,
                    KeystrokeTemplate.is_active == True
                )
            )
        )
        existing_template = result.scalar_one_or_none()
        
        if existing_template:
            # Update existing template
            existing_template.template_data = template_data
            existing_template.sample_count = len(data.samples)
            existing_template.phrase = data.phrase
            existing_template.phrase_hash = hash(data.phrase) if data.phrase else None
            template = existing_template
        else:
            # Create new template
            template = KeystrokeTemplate(
                user_id=user.id,
                tenant_id=user.tenant_id,
                template_data=template_data,
                phrase=data.phrase,
                phrase_hash=hash(data.phrase) if data.phrase else None,
                sample_count=len(data.samples),
                is_primary=True,
                algorithm="random_forest"
            )
            db.add(template)
        
        await db.commit()
        await db.refresh(template)
        
        # Create enrollment session record
        session = KeystrokeSession(
            user_id=user.id,
            tenant_id=user.tenant_id,
            session_type="enrollment",
            phrase=data.phrase,
            keystroke_data={"sample_count": len(data.samples)},
            status="completed",
            device_info={
                "ip": request.client.host,
                "user_agent": request.headers.get("user-agent")
            }
        )
        db.add(session)
        await db.commit()
        
        return EnrollResponse(
            success=True,
            message="Keystroke pattern enrolled successfully",
            template_id=template.id,
            sample_count=len(data.samples),
            features_count=template_data.get("feature_count", 0)
        )
        
    except Exception as e:
        logger.error(f"Enrollment error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Enrollment failed: {str(e)}"
        )


@router.post("/verify", response_model=VerifyResponse)
async def verify_keystroke(
    request: Request,
    data: VerifyRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user's keystroke pattern against stored template
    """
    # Get user's template
    result = await db.execute(
        select(KeystrokeTemplate).where(
            and_(
                KeystrokeTemplate.user_id == user.id,
                KeystrokeTemplate.is_active == True
            )
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No keystroke template found. Please enroll first."
        )
    
    try:
        # Create verification session
        session = KeystrokeSession(
            user_id=user.id,
            tenant_id=user.tenant_id,
            session_type="verification",
            phrase=data.phrase,
            keystroke_data={"events": data.events},
            status="processing",
            device_info={
                "ip": request.client.host,
                "user_agent": request.headers.get("user-agent")
            }
        )
        db.add(session)
        await db.commit()
        
        # Perform verification
        verification_result = keystroke_engine.verify(
            template=template.template_data,
            attempt=data.events,
            threshold=data.threshold or 0.75
        )
        
        # Update session with results
        session.status = "completed"
        session.score = verification_result.get("score")
        session.threshold = data.threshold or 0.75
        session.is_match = verification_result.get("is_match")
        session.confidence = verification_result.get("confidence")
        
        await db.commit()
        
        # Calculate risk score
        context = {
            "time_since_last_login": 0,  # Would calculate from last login
            "is_new_device": False,
            "is_new_location": False,
            "is_suspicious_ip": False
        }
        risk_score = keystroke_engine.calculate_risk_score(verification_result, context)
        
        return VerifyResponse(
            success=True,
            is_match=verification_result.get("is_match"),
            score=verification_result.get("score"),
            threshold=verification_result.get("threshold"),
            confidence=verification_result.get("confidence"),
            risk_score=risk_score,
            message="Verification successful" if verification_result.get("is_match") else "Pattern mismatch detected"
        )
        
    except Exception as e:
        logger.error(f"Verification error: {e}")
        
        # Update session as failed
        if session:
            session.status = "failed"
            session.error_message = str(e)
            await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Verification failed: {str(e)}"
        )


@router.get("/template", response_model=TemplateResponse)
async def get_template(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's keystroke template information"""
    result = await db.execute(
        select(KeystrokeTemplate).where(
            and_(
                KeystrokeTemplate.user_id == user.id,
                KeystrokeTemplate.is_active == True
            )
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        return TemplateResponse(
            success=True,
            has_template=False,
            message="No template found"
        )
    
    return TemplateResponse(
        success=True,
        has_template=True,
        template_id=template.id,
        sample_count=template.sample_count,
        phrase_preview=template.phrase[:3] + "***" if template.phrase else None,
        algorithm=template.algorithm,
        accuracy_score=template.accuracy_score,
        created_at=template.created_at.isoformat() if template.created_at else None,
        last_used_at=template.last_used_at.isoformat() if template.last_used_at else None
    )


@router.put("/template/{template_id}")
async def update_template(
    template_id: str,
    data: UpdateTemplateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update template with new sample (adaptive learning)"""
    result = await db.execute(
        select(KeystrokeTemplate).where(
            and_(
                KeystrokeTemplate.id == template_id,
                KeystrokeTemplate.user_id == user.id
            )
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    try:
        # Update template with new sample
        updated_data = keystroke_engine.update_template(
            template=template.template_data,
            new_sample=data.events
        )
        
        template.template_data = updated_data
        template.sample_count = updated_data.get("sample_count", template.sample_count)
        
        await db.commit()
        
        return {
            "success": True,
            "message": "Template updated successfully",
            "sample_count": template.sample_count
        }
        
    except Exception as e:
        logger.error(f"Template update error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Update failed: {str(e)}"
        )


@router.delete("/template/{template_id}")
async def delete_template(
    template_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete user's keystroke template"""
    result = await db.execute(
        select(KeystrokeTemplate).where(
            and_(
                KeystrokeTemplate.id == template_id,
                KeystrokeTemplate.user_id == user.id
            )
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    template.is_active = False
    await db.commit()
    
    return {
        "success": True,
        "message": "Template deleted successfully"
    }


@router.get("/sessions")
async def get_keystroke_sessions(
    limit: int = 10,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's keystroke session history"""
    result = await db.execute(
        select(KeystrokeSession).where(
            KeystrokeSession.user_id == user.id
        ).order_by(desc(KeystrokeSession.created_at)).limit(limit)
    )
    sessions = result.scalars().all()
    
    return {
        "success": True,
        "sessions": [s.to_dict() for s in sessions]
    }


@router.get("/score/{user_id}")
async def get_keystroke_score(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get keystroke authentication score for a user
    (Admin/Manager only)
    """
    # Check permissions
    if current_user.primary_role.value not in ["super_admin", "tenant_admin", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    # Get user's template
    result = await db.execute(
        select(KeystrokeTemplate).where(
            and_(
                KeystrokeTemplate.user_id == user_id,
                KeystrokeTemplate.tenant_id == current_user.tenant_id,
                KeystrokeTemplate.is_active == True
            )
        )
    )
    template = result.scalar_one_or_none()
    
    if not template:
        return {
            "success": True,
            "has_template": False,
            "message": "User has no keystroke template"
        }
    
    # Get recent verification sessions
    sessions_result = await db.execute(
        select(KeystrokeSession).where(
            and_(
                KeystrokeSession.user_id == user_id,
                KeystrokeSession.session_type == "verification"
            )
        ).order_by(desc(KeystrokeSession.created_at)).limit(10)
    )
    recent_sessions = sessions_result.scalars().all()
    
    # Calculate average score
    scores = [s.score for s in recent_sessions if s.score is not None]
    avg_score = sum(scores) / len(scores) if scores else None
    
    return {
        "success": True,
        "has_template": True,
        "template_id": template.id,
        "sample_count": template.sample_count,
        "algorithm": template.algorithm,
        "accuracy_score": template.accuracy_score,
        "recent_average_score": avg_score,
        "total_verifications": len(scores),
        "successful_verifications": sum(1 for s in recent_sessions if s.is_match),
        "created_at": template.created_at.isoformat() if template.created_at else None
    }
