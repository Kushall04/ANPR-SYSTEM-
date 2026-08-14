import json
from models import ConsentEvent


class EventService:
    """Propagates consent changes to connected applications (mock webhook delivery)."""

    def publish(self, db, consent, event_type, extra=None):
        payload = {
            "consent_id": consent.id,
            "customer_id": consent.customer_id,
            "app_id": consent.app_id,
            "purpose": consent.purpose,
            "status": consent.status,
            "event_type": event_type,
            "extra": extra or {},
        }
        event = ConsentEvent(
            consent_id=consent.id,
            app_id=consent.app_id,
            event_type=event_type,
            payload=json.dumps(payload),
            delivered=True,
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    def list_for_consent(self, db, consent_id):
        return (
            db.query(ConsentEvent)
            .filter(ConsentEvent.consent_id == consent_id)
            .order_by(ConsentEvent.created_at.desc())
            .all()
        )
