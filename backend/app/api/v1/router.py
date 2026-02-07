"""
API Router - Main v1 routes
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, users, keystroke, tenants, billing, analytics, health

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["User Management"])
api_router.include_router(keystroke.router, prefix="/keystroke", tags=["Keystroke Dynamics"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["Tenant Management"])
api_router.include_router(billing.router, prefix="/billing", tags=["Billing & Subscriptions"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(health.router, prefix="/health", tags=["System Health"])
