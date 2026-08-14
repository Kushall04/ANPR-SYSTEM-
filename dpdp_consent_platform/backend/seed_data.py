from datetime import datetime, timedelta

from database import Base, SessionLocal, engine
from models import AuditLog, ConnectedApp, Consent, ConsentEvent, Customer


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(Customer).count() > 0:
        print("Database already seeded.")
        db.close()
        return

    customers = [
        Customer(name="Rahul Sharma", email="rahul@example.com", phone="9876543210"),
        Customer(name="Priya Patel", email="priya@example.com", phone="9123456780"),
    ]
    apps = [
        ConnectedApp(name="HDFC Core Banking", category="Banking", webhook_url="/mock/banking"),
        ConnectedApp(name="PolicyBazaar Underwriting", category="Insurance", webhook_url="/mock/insurance"),
        ConnectedApp(name="Flipkart Commerce", category="E-commerce", webhook_url="/mock/ecommerce"),
        ConnectedApp(name="Zoho HRMS", category="HR", webhook_url="/mock/hrms"),
        ConnectedApp(name="AdTech Partners", category="Advertising", webhook_url="/mock/adtech"),
    ]
    db.add_all(customers + apps)
    db.commit()

    c1 = customers[0]
    expired = Consent(
        customer_id=c1.id,
        app_id=apps[4].id,
        purpose="Third-party Advertising",
        data_categories='["Phone", "Email", "Purchase History", "Location"]',
        legal_notice="",
        status="ACTIVE",
        retention_days=30,
        given_at=datetime.utcnow() - timedelta(days=400),
        expires_at=datetime.utcnow() - timedelta(days=10),
    )
    active = Consent(
        customer_id=c1.id,
        app_id=apps[0].id,
        purpose="Account Data Sharing",
        data_categories='["Name", "Account Number", "PAN"]',
        legal_notice="Customer authorizes sharing with approved fintech partners.",
        status="ACTIVE",
        retention_days=365,
        expires_at=datetime.utcnow() + timedelta(days=300),
    )
    withdrawn = Consent(
        customer_id=c1.id,
        app_id=apps[2].id,
        purpose="Marketing Communications",
        data_categories='["Email", "Phone"]',
        legal_notice="Marketing consent for promotional campaigns.",
        status="WITHDRAWN",
        retention_days=180,
        withdrawn_at=datetime.utcnow() - timedelta(days=3),
    )
    db.add_all([expired, active, withdrawn])
    db.commit()

    db.add_all([
        AuditLog(customer_id=c1.id, consent_id=active.id, action="CONSENT_GIVEN", details="Seeded active consent"),
        AuditLog(customer_id=c1.id, consent_id=withdrawn.id, action="CONSENT_WITHDRAWN", details="Seeded withdrawal"),
        ConsentEvent(consent_id=withdrawn.id, app_id=apps[2].id, event_type="CONSENT_WITHDRAWN", payload='{"status":"WITHDRAWN"}', delivered=True),
    ])
    db.commit()
    db.close()
    print("Seed complete.")


if __name__ == "__main__":
    seed()
