import json

import pika

from config import CONSENT_QUEUE, RABBITMQ_URL
from models import ConsentEvent


class EventService:
    """Publishes consent events to RabbitMQ and stores delivery records in PostgreSQL."""

    def _publish_to_rabbitmq(self, payload):
        try:
            params = pika.URLParameters(RABBITMQ_URL)
            connection = pika.BlockingConnection(params)
            channel = connection.channel()
            channel.queue_declare(queue=CONSENT_QUEUE, durable=True)
            channel.basic_publish(
                exchange="",
                routing_key=CONSENT_QUEUE,
                body=json.dumps(payload),
                properties=pika.BasicProperties(delivery_mode=2),
            )
            connection.close()
            return True
        except Exception as exc:
            print(f"[RabbitMQ] publish failed: {exc}")
            return False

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
        delivered = self._publish_to_rabbitmq(payload)
        event = ConsentEvent(
            consent_id=consent.id,
            app_id=consent.app_id,
            event_type=event_type,
            payload=json.dumps(payload),
            delivered=delivered,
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
