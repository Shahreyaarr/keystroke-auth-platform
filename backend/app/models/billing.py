"""
Billing and Subscription Models
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, ForeignKey, Enum, Boolean, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum
import uuid


def generate_invoice_id():
    """Generate unique invoice ID"""
    return f"INV-{uuid.uuid4().hex[:8].upper()}"


def generate_payment_id():
    """Generate unique payment ID"""
    return f"PAY-{uuid.uuid4().hex[:8].upper()}"


class PlanInterval(str, enum.Enum):
    """Billing interval"""
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class Plan(Base):
    """Subscription plans"""
    __tablename__ = "plans"
    
    id = Column(String(50), primary_key=True)
    
    # Basic info
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Pricing (in INR for India, USD for international)
    price_inr = Column(Integer, nullable=False)  # Price in paise (₹2999 = 299900)
    price_usd = Column(Integer, nullable=True)   # Price in cents ($29.99 = 2999)
    
    # Billing
    interval = Column(Enum(PlanInterval), default=PlanInterval.MONTHLY)
    trial_days = Column(Integer, default=14)
    
    # Features
    features = Column(JSON, default=list)  # List of feature names
    limits = Column(JSON, default=dict)    # Usage limits
    
    # Limits structure:
    # {
    #   "users": 100,
    #   "authentications_per_month": 10000,
    #   "api_calls_per_minute": 100,
    #   "storage_gb": 10,
    #   "support_level": "email"
    # }
    
    # Status
    is_active = Column(Boolean, default=True)
    is_public = Column(Boolean, default=True)  # Show on pricing page
    sort_order = Column(Integer, default=0)
    
    # Styling
    highlight = Column(Boolean, default=False)  # "Most Popular" badge
    button_text = Column(String(50), default="Subscribe")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    subscriptions = relationship("Subscription", back_populates="plan")
    
    def __repr__(self):
        return f"<Plan {self.name}>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "price_inr": self.price_inr,
            "price_inr_formatted": f"₹{self.price_inr / 100:,.0f}" if self.price_inr else None,
            "price_usd": self.price_usd,
            "price_usd_formatted": f"${self.price_usd / 100:.2f}" if self.price_usd else None,
            "interval": self.interval.value if self.interval else None,
            "trial_days": self.trial_days,
            "features": self.features,
            "limits": self.limits,
            "is_active": self.is_active,
            "highlight": self.highlight,
            "button_text": self.button_text
        }


class SubscriptionStatus(str, enum.Enum):
    """Subscription status"""
    TRIAL = "trial"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    SUSPENDED = "suspended"


class Subscription(Base):
    """Tenant subscriptions"""
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    plan_id = Column(String(50), ForeignKey("plans.id"), nullable=False)
    
    # Status
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.TRIAL)
    
    # Dates
    trial_started_at = Column(DateTime(timezone=True), nullable=True)
    trial_ends_at = Column(DateTime(timezone=True), nullable=True)
    subscribed_at = Column(DateTime(timezone=True), nullable=True)
    current_period_start = Column(DateTime(timezone=True), nullable=True)
    current_period_end = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    cancel_at_period_end = Column(Boolean, default=False)
    
    # Payment provider
    payment_provider = Column(String(50), nullable=True)  # razorpay, stripe
    provider_subscription_id = Column(String(255), nullable=True)
    
    # Usage tracking
    usage_this_period = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    tenant = relationship("Tenant", back_populates="subscriptions")
    plan = relationship("Plan", back_populates="subscriptions")
    invoices = relationship("Invoice", back_populates="subscription")
    
    # Indexes
    __table_args__ = (
        Index('idx_sub_tenant_status', 'tenant_id', 'status'),
        Index('idx_sub_period_end', 'current_period_end'),
    )
    
    def __repr__(self):
        return f"<Subscription {self.tenant_id} - {self.plan_id}>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "plan": self.plan.to_dict() if self.plan else None,
            "status": self.status.value if self.status else None,
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
            "current_period_end": self.current_period_end.isoformat() if self.current_period_end else None,
            "cancel_at_period_end": self.cancel_at_period_end,
            "usage_this_period": self.usage_this_period
        }


class InvoiceStatus(str, enum.Enum):
    """Invoice status"""
    DRAFT = "draft"
    OPEN = "open"
    PAID = "paid"
    UNCOLLECTIBLE = "uncollectible"
    VOID = "void"


class Invoice(Base):
    """Invoices"""
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_number = Column(String(50), unique=True, nullable=False, default=generate_invoice_id)
    
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True)
    
    # Amounts (in paise/cents)
    subtotal = Column(Integer, nullable=False)
    tax_amount = Column(Integer, default=0)
    total = Column(Integer, nullable=False)
    currency = Column(String(3), default="INR")
    
    # Status
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.DRAFT)
    
    # Dates
    invoice_date = Column(DateTime(timezone=True), server_default=func.now())
    due_date = Column(DateTime(timezone=True), nullable=False)
    paid_at = Column(DateTime(timezone=True), nullable=True)
    
    # Line items
    line_items = Column(JSON, default=list)
    
    # Notes
    description = Column(Text, nullable=True)
    footer_note = Column(Text, nullable=True)
    
    # Payment provider
    provider_invoice_id = Column(String(255), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    subscription = relationship("Subscription", back_populates="invoices")
    payments = relationship("Payment", back_populates="invoice")
    
    def __repr__(self):
        return f"<Invoice {self.invoice_number}>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "invoice_number": self.invoice_number,
            "subtotal": self.subtotal,
            "subtotal_formatted": self._format_amount(self.subtotal),
            "tax_amount": self.tax_amount,
            "tax_amount_formatted": self._format_amount(self.tax_amount),
            "total": self.total,
            "total_formatted": self._format_amount(self.total),
            "currency": self.currency,
            "status": self.status.value if self.status else None,
            "invoice_date": self.invoice_date.isoformat() if self.invoice_date else None,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "line_items": self.line_items
        }
    
    def _format_amount(self, amount):
        if self.currency == "INR":
            return f"₹{amount / 100:,.2f}"
        else:
            return f"${amount / 100:.2f}"


class PaymentStatus(str, enum.Enum):
    """Payment status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class Payment(Base):
    """Payments"""
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    payment_id = Column(String(50), unique=True, nullable=False, default=generate_payment_id)
    
    tenant_id = Column(String(50), ForeignKey("tenants.id"), nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    
    # Amount
    amount = Column(Integer, nullable=False)
    currency = Column(String(3), default="INR")
    
    # Status
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING)
    
    # Payment method
    payment_method = Column(String(50), nullable=True)  # card, upi, netbanking, etc.
    payment_method_details = Column(JSON, nullable=True)
    
    # Provider info
    provider = Column(String(50), nullable=True)  # razorpay, stripe
    provider_payment_id = Column(String(255), nullable=True)
    
    # Failure info
    failure_reason = Column(Text, nullable=True)
    failure_code = Column(String(100), nullable=True)
    
    # Refund info
    refunded_amount = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="payments")
    
    def __repr__(self):
        return f"<Payment {self.payment_id}>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "payment_id": self.payment_id,
            "amount": self.amount,
            "amount_formatted": f"₹{self.amount / 100:,.2f}" if self.currency == "INR" else f"${self.amount / 100:.2f}",
            "currency": self.currency,
            "status": self.status.value if self.status else None,
            "payment_method": self.payment_method,
            "provider": self.provider,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }
