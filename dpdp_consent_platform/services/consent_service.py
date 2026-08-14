import json
from datetime import datetime, timedelta

from models import Consent, ConnectedApp, Customer
from services.audit_service import AuditService
from services.event_service import EventService


class ConsentService:
    def __init__(self):
        self.audit = AuditService()
        self.events = EventService()

    def _serialize_categories(self, categories):
        return json.dumps(categories)

    def _deserialize_categories(self, raw):
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return []

    def create_consent(self, db, payload):
        customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
        app = db.query(ConnectedApp).filter(ConnectedApp.id == payload.app_id).first()
        if not customer or not app:
            return None, "Customer or application not found"

        expires_at = datetime.utcnow() + timedelta(days=payload.retention_days)
        consent = Consent(
            customer_id=payload.customer_id,
            app_id=payload.app_id,
            purpose=payload.purpose,
            data_categories=self._serialize_categories(payload.data_categories),
            legal_notice=payload.legal_notice,
            retention_days=payload.retention_days,
            expires_at=expires_at,
            status="ACTIVE",
        )
        db.add(consent)
        db.commit()
        db.refresh(consent)

        self.audit.log(
            db,
            action="CONSENT_GIVEN",
            customer_id=customer.id,
            consent_id=consent.id,
            details=f"Purpose: {consent.purpose} | App: {app.name}",
        )
        self.events.publish(db, consent, "CONSENT_GRANTED")

        return consent, None

    def withdraw_consent(self, db, consent_id):
        consent = db.query(Consent).filter(Consent.id == consent_id).first()
        if not consent:
            return None, "Consent not found"
        if consent.status == "WITHDRAWN":
            return consent, "Consent already withdrawn"

        consent.status = "WITHDRAWN"
        consent.withdrawn_at = datetime.utcnow()
        db.commit()
        db.refresh(consent)

        self.audit.log(
            db,
            action="CONSENT_WITHDRAWN",
            customer_id=consent.customer_id,
            consent_id=consent.id,
            details="Customer withdrew consent. Data sharing stopped.",
        )
        self.events.publish(
            db,
            consent,
            "CONSENT_WITHDRAWN",
            extra={"message": "Stop processing personal data immediately"},
        )

        return consent, None

    def list_consents(self, db, customer_id=None, status=None):
        query = db.query(Consent, Customer, ConnectedApp).join(
            Customer, Consent.customer_id == Customer.id
        ).join(ConnectedApp, Consent.app_id == ConnectedApp.id)

        if customer_id:
            query = query.filter(Consent.customer_id == customer_id)
        if status:
            query = query.filter(Consent.status == status)

        rows = query.order_by(Consent.given_at.desc()).all()
        results = []
        for consent, customer, app in rows:
            results.append({
                "id": consent.id,
                "customer_id": customer.id,
                "customer_name": customer.name,
                "app_id": app.id,
                "app_name": app.name,
                "app_category": app.category,
                "purpose": consent.purpose,
                "data_categories": self._deserialize_categories(consent.data_categories),
                "status": consent.status,
                "retention_days": consent.retention_days,
                "given_at": consent.given_at,
                "expires_at": consent.expires_at,
                "withdrawn_at": consent.withdrawn_at,
            })
        return results
