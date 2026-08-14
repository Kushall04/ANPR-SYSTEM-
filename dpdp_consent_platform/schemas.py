from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ConsentCreate(BaseModel):
    customer_id: int
    app_id: int
    purpose: str
    data_categories: List[str]
    retention_days: int = Field(default=365, ge=1, le=3650)
    legal_notice: Optional[str] = None


class ConsentOut(BaseModel):
    id: int
    customer_id: int
    customer_name: str
    app_id: int
    app_name: str
    app_category: str
    purpose: str
    data_categories: str
    status: str
    retention_days: int
    given_at: datetime
    expires_at: Optional[datetime]
    withdrawn_at: Optional[datetime]

    class Config:
        from_attributes = True


class AuditLogOut(BaseModel):
    id: int
    action: str
    actor: str
    details: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class PrivacyNoticeRequest(BaseModel):
    legal_text: str
    language: str = "English"


class ComplianceQuery(BaseModel):
    question: str


class RiskAlert(BaseModel):
    severity: str
    title: str
    description: str
    consent_id: Optional[int] = None


class DigitalTwinInsight(BaseModel):
    privacy_score: int
    active_consents: int
    withdrawn_consents: int
    vendors_with_access: int
    unused_vendors: int
    recommendations: List[str]
    risk_alerts: List[RiskAlert]
