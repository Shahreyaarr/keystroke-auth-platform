"""
System Health Endpoints
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging

from app.core.database import get_db, async_engine
from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/")
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "service": "keystroke-auth-api",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/detailed")
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """Detailed health check with database connectivity"""
    health = {
        "status": "healthy",
        "service": "keystroke-auth-api",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {}
    }
    
    # Database check
    try:
        result = await db.execute(text("SELECT 1"))
        health["checks"]["database"] = {
            "status": "healthy",
            "message": "Database connection successful"
        }
    except Exception as e:
        health["checks"]["database"] = {
            "status": "unhealthy",
            "message": str(e)
        }
        health["status"] = "degraded"
    
    # Configuration check
    health["checks"]["configuration"] = {
        "status": "healthy",
        "debug_mode": settings.DEBUG,
        "environment": "development" if settings.DEBUG else "production"
    }
    
    return health


@router.get("/metrics")
async def get_metrics():
    """Get system metrics (Prometheus format)"""
    # This would return Prometheus metrics in production
    return {
        "status": "healthy",
        "metrics": {
            "requests_total": 0,
            "requests_per_second": 0,
            "average_response_time_ms": 0,
            "error_rate": 0
        }
    }


from datetime import datetime
