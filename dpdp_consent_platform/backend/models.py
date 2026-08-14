from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    phone = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)

    consents = relationship("Consent", back_populates="customer", cascade="all, delete-orphan")


class ConnectedApp(Base):
    __tablename__ = "connected_apps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    category = Column(String(80), nullable=False)
    webhook_url = Column(String(300))
    is_active = Column(Boolean, default=True)

    consents = relationship("Consent", back_populates="app")


class Consent(Base):
    __tablename__ = "consents"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    app_id = Column(Integer, ForeignKey("connected_apps.id"), nullable=False)
    purpose = Column(String(120), nullable=False)
    data_categories = Column(Text, nullable=False)
    legal_notice = Column(Text)
    status = Column(String(20), default="ACTIVE")
    retention_days = Column(Integer, default=365)
    given_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
    withdrawn_at = Column(DateTime)

    customer = relationship("Customer", back_populates="consents")
    app = relationship("ConnectedApp", back_populates="consents")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    consent_id = Column(Integer, ForeignKey("consents.id"))
    action = Column(String(60), nullable=False)
    actor = Column(String(120), default="customer")
    details = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class ConsentEvent(Base):
    __tablename__ = "consent_events"

    id = Column(Integer, primary_key=True, index=True)
    consent_id = Column(Integer, ForeignKey("consents.id"))
    app_id = Column(Integer, ForeignKey("connected_apps.id"))
    event_type = Column(String(60), nullable=False)
    payload = Column(Text)
    delivered = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
