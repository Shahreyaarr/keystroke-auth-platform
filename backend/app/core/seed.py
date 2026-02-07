"""
Database Seeding - Initial Data
"""

import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.tenant import Tenant, TenantConfig
from app.models.user import User, UserStatus, UserRole, RolePermission
from app.models.billing import Plan
from app.models.keystroke import KeystrokeTemplate

logger = logging.getLogger(__name__)


async def seed_plans(db: AsyncSession):
    """Seed subscription plans"""
    plans = [
        {
            "id": "starter",
            "name": "Starter",
            "description": "Perfect for small teams and startups",
            "price_inr": 299900,  # ₹2,999
            "price_usd": 3999,     # $39.99
            "interval": "monthly",
            "trial_days": 14,
            "features": [
                "Up to 100 users",
                "10,000 authentications/month",
                "Basic analytics",
                "Email support",
                "API access"
            ],
            "limits": {
                "users": 100,
                "authentications_per_month": 10000,
                "api_calls_per_minute": 100,
                "storage_gb": 10,
                "support_level": "email"
            },
            "sort_order": 1
        },
        {
            "id": "growth",
            "name": "Growth",
            "description": "For growing businesses with advanced needs",
            "price_inr": 1499900,  # ₹14,999
            "price_usd": 19999,     # $199.99
            "interval": "monthly",
            "trial_days": 14,
            "features": [
                "Up to 500 users",
                "50,000 authentications/month",
                "Advanced analytics",
                "Priority support",
                "White-label options",
                "Custom integrations"
            ],
            "limits": {
                "users": 500,
                "authentications_per_month": 50000,
                "api_calls_per_minute": 500,
                "storage_gb": 50,
                "support_level": "priority"
            },
            "highlight": True,
            "button_text": "Start Free Trial",
            "sort_order": 2
        },
        {
            "id": "business",
            "name": "Business",
            "description": "Enterprise-grade security and scale",
            "price_inr": 4999900,  # ₹49,999
            "price_usd": 59999,     # $599.99
            "interval": "monthly",
            "trial_days": 14,
            "features": [
                "Unlimited users",
                "200,000 authentications/month",
                "Real-time analytics",
                "24/7 phone support",
                "Full white-label",
                "Dedicated account manager",
                "SLA guarantee"
            ],
            "limits": {
                "users": -1,  # Unlimited
                "authentications_per_month": 200000,
                "api_calls_per_minute": 2000,
                "storage_gb": 200,
                "support_level": "24/7"
            },
            "sort_order": 3
        },
        {
            "id": "enterprise",
            "name": "Enterprise",
            "description": "Custom solutions for large organizations",
            "price_inr": 0,
            "price_usd": 0,
            "interval": "yearly",
            "trial_days": 30,
            "features": [
                "Everything in Business",
                "Custom deployment options",
                "On-premise installation",
                "Dedicated infrastructure",
                "Custom ML models",
                "Compliance consulting"
            ],
            "limits": {
                "users": -1,
                "authentications_per_month": -1,
                "api_calls_per_minute": -1,
                "storage_gb": -1,
                "support_level": "dedicated"
            },
            "is_public": False,
            "button_text": "Contact Sales",
            "sort_order": 4
        }
    ]
    
    for plan_data in plans:
        result = await db.execute(select(Plan).where(Plan.id == plan_data["id"]))
        if not result.scalar_one_or_none():
            plan = Plan(**plan_data)
            db.add(plan)
            logger.info(f"Created plan: {plan_data['name']}")
    
    await db.commit()


async def seed_roles(db: AsyncSession):
    """Seed role permissions"""
    roles = [
        {
            "name": "super_admin",
            "description": "Platform super administrator",
            "permissions": ["*"],
            "is_system": True
        },
        {
            "name": "tenant_admin",
            "description": "Tenant administrator",
            "permissions": [
                "users:*",
                "tenants:read",
                "tenants:update",
                "billing:*",
                "analytics:*",
                "settings:*"
            ],
            "is_system": True
        },
        {
            "name": "manager",
            "description": "Manager with limited admin access",
            "permissions": [
                "users:read",
                "users:create",
                "analytics:read",
                "reports:*"
            ],
            "is_system": True
        },
        {
            "name": "user",
            "description": "Regular user",
            "permissions": [
                "users:read:self",
                "users:update:self",
                "keystroke:*:self"
            ],
            "is_system": True
        }
    ]
    
    for role_data in roles:
        result = await db.execute(select(RolePermission).where(RolePermission.name == role_data["name"]))
        if not result.scalar_one_or_none():
            role = RolePermission(**role_data)
            db.add(role)
            logger.info(f"Created role: {role_data['name']}")
    
    await db.commit()


async def seed_demo_data(db: AsyncSession):
    """Seed demo tenant and users"""
    # Check if demo tenant exists
    result = await db.execute(select(Tenant).where(Tenant.slug == "demo-tenant"))
    if result.scalar_one_or_none():
        logger.info("Demo tenant already exists, skipping")
        return
    
    # Create demo tenant
    demo_tenant = Tenant(
        id="tnt_demo_001",
        name="Demo Corporation",
        slug="demo-tenant",
        domain="demo.keystrokeauth.com",
        email="admin@demo.com",
        phone="+91-9876543210",
        address="123 Business Park, Jaipur, Rajasthan",
        plan_id="growth",
        plan_status="trial",
        trial_ends_at=datetime.utcnow() + timedelta(days=14),
        is_active=True,
        is_verified=True
    )
    db.add(demo_tenant)
    await db.flush()
    
    # Create tenant config
    demo_config = TenantConfig(
        tenant_id=demo_tenant.id,
        primary_color="#1976d2",
        secondary_color="#dc004e",
        accent_color="#4caf50",
        login_title="Demo Corporation Login",
        login_subtitle="Secure authentication with keystroke dynamics",
        show_powered_by=True
    )
    db.add(demo_config)
    
    # Create demo admin user
    demo_admin = User(
        id="usr_demo_admin",
        tenant_id=demo_tenant.id,
        email="demo@example.com",
        username="demo_admin",
        first_name="Demo",
        last_name="Admin",
        phone="+91-9876543210",
        password_hash=get_password_hash("Demo@123"),
        status=UserStatus.ACTIVE,
        primary_role=UserRole.TENANT_ADMIN,
        is_email_verified=True,
        last_login_at=datetime.utcnow()
    )
    db.add(demo_admin)
    
    # Create demo users
    demo_users = [
        {
            "email": "john.smith@demo.com",
            "first_name": "John",
            "last_name": "Smith",
            "role": UserRole.MANAGER
        },
        {
            "email": "jane.doe@demo.com",
            "first_name": "Jane",
            "last_name": "Doe",
            "role": UserRole.USER
        },
        {
            "email": "bob.wilson@demo.com",
            "first_name": "Bob",
            "last_name": "Wilson",
            "role": UserRole.USER
        }
    ]
    
    for i, user_data in enumerate(demo_users):
        user = User(
            id=f"usr_demo_{i+1:03d}",
            tenant_id=demo_tenant.id,
            email=user_data["email"],
            first_name=user_data["first_name"],
            last_name=user_data["last_name"],
            password_hash=get_password_hash("Demo@123"),
            status=UserStatus.ACTIVE,
            primary_role=user_data["role"],
            is_email_verified=True
        )
        db.add(user)
    
    logger.info("Created demo tenant with users")


async def seed_super_admin(db: AsyncSession):
    """Seed super admin user"""
    result = await db.execute(select(User).where(User.email == "admin@keystrokeauth.com"))
    if result.scalar_one_or_none():
        logger.info("Super admin already exists, skipping")
        return
    
    # Create platform tenant for super admin
    platform_tenant = Tenant(
        id="tnt_platform",
        name="KeyStroke Auth Platform",
        slug="platform",
        domain="app.keystrokeauth.com",
        email="admin@keystrokeauth.com",
        plan_id="enterprise",
        plan_status="active",
        is_active=True,
        is_verified=True
    )
    db.add(platform_tenant)
    await db.flush()
    
    # Create super admin
    super_admin = User(
        id="usr_super_admin",
        tenant_id=platform_tenant.id,
        email="admin@keystrokeauth.com",
        username="superadmin",
        first_name="Platform",
        last_name="Administrator",
        password_hash=get_password_hash("Admin@123"),
        status=UserStatus.ACTIVE,
        primary_role=UserRole.SUPER_ADMIN,
        is_email_verified=True,
        is_phone_verified=True
    )
    db.add(super_admin)
    
    logger.info("Created super admin user")


async def seed_data():
    """Main seed function"""
    logger.info("Starting database seeding...")
    
    async with AsyncSessionLocal() as db:
        try:
            # Seed in order
            await seed_plans(db)
            await seed_roles(db)
            await seed_super_admin(db)
            await seed_demo_data(db)
            
            await db.commit()
            logger.info("Database seeding completed successfully")
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Seeding failed: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(seed_data())
