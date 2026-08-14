from models import AuditLog


class AuditService:
    def log(self, db, action, customer_id=None, consent_id=None, details=None, actor="customer"):
        entry = AuditLog(
            customer_id=customer_id,
            consent_id=consent_id,
            action=action,
            actor=actor,
            details=details,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry
