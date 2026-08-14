import os
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import AuditLog, ConnectedApp, Consent, ConsentEvent, Customer
from schemas import ComplianceQuery, ConsentCreate, PrivacyNoticeRequest
from seed_data import seed
from services.ai_service import AIService
from services.consent_service import ConsentService

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(
    title="DPDP Consent Management Platform",
    description="AI-Powered Consent Management for DPDP Act compliance",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

consent_service = ConsentService()
ai_service = AIService()


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    seed()


# ── UI Routes ──────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    stats = {
        "customers": db.query(Customer).count(),
        "active_consents": db.query(Consent).filter(Consent.status == "ACTIVE").count(),
        "withdrawn": db.query(Consent).filter(Consent.status == "WITHDRAWN").count(),
        "audit_logs": db.query(AuditLog).count(),
        "connected_apps": db.query(ConnectedApp).count(),
    }
    return templates.TemplateResponse(request, "index.html", {"stats": stats})


@app.get("/portal", response_class=HTMLResponse)
def portal(request: Request, db: Session = Depends(get_db)):
    customers = db.query(Customer).all()
    apps = db.query(ConnectedApp).filter(ConnectedApp.is_active == True).all()
    return templates.TemplateResponse(
        request,
        "portal.html",
        {"customers": customers, "apps": apps},
    )


@app.get("/consents", response_class=HTMLResponse)
def consents_page(request: Request):
    return templates.TemplateResponse(request, "consents.html")


@app.get("/audit", response_class=HTMLResponse)
def audit_page(request: Request):
    return templates.TemplateResponse(request, "audit.html")


@app.get("/ai", response_class=HTMLResponse)
def ai_page(request: Request, db: Session = Depends(get_db)):
    customers = db.query(Customer).all()
    return templates.TemplateResponse(request, "ai.html", {"customers": customers})


# ── API: Consent Management ────────────────────────────────

@app.get("/api/customers")
def list_customers(db: Session = Depends(get_db)):
    rows = db.query(Customer).all()
    return [{"id": c.id, "name": c.name, "email": c.email, "phone": c.phone} for c in rows]


@app.get("/api/apps")
def list_apps(db: Session = Depends(get_db)):
    rows = db.query(ConnectedApp).filter(ConnectedApp.is_active == True).all()
    return [{"id": a.id, "name": a.name, "category": a.category} for a in rows]


@app.get("/api/consents")
def list_consents(customer_id: Optional[int] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    return consent_service.list_consents(db, customer_id=customer_id, status=status)


@app.post("/api/consents")
def create_consent(payload: ConsentCreate, db: Session = Depends(get_db)):
    if not payload.legal_notice:
        payload.legal_notice = ai_service.suggest_purpose_notice(payload.purpose)

    consent, error = consent_service.create_consent(db, payload)
    if error:
        raise HTTPException(status_code=404, detail=error)
    return {"message": "Consent granted successfully", "consent_id": consent.id}


@app.post("/api/consents/{consent_id}/withdraw")
def withdraw_consent(consent_id: int, db: Session = Depends(get_db)):
    consent, error = consent_service.withdraw_consent(db, consent_id)
    if error and not consent:
        raise HTTPException(status_code=404, detail=error)
    return {
        "message": "Consent withdrawn. Connected applications notified to stop processing.",
        "consent_id": consent.id,
        "status": consent.status,
        "warning": error,
    }


@app.get("/api/consents/{consent_id}/events")
def consent_events(consent_id: int, db: Session = Depends(get_db)):
    events = consent_service.events.list_for_consent(db, consent_id)
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "payload": e.payload,
            "delivered": e.delivered,
            "created_at": e.created_at,
        }
        for e in events
    ]


# ── API: Audit ─────────────────────────────────────────────

@app.get("/api/audit")
def audit_logs(db: Session = Depends(get_db)):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "action": r.action,
            "actor": r.actor,
            "details": r.details,
            "created_at": r.created_at,
        }
        for r in rows
    ]


# ── API: AI Features ───────────────────────────────────────

@app.post("/api/ai/privacy-notice")
def privacy_notice(payload: PrivacyNoticeRequest):
    return ai_service.simplify_privacy_notice(payload.legal_text, payload.language)


@app.get("/api/ai/risk-engine")
def risk_engine(customer_id: Optional[int] = None, db: Session = Depends(get_db)):
    alerts = ai_service.detect_risks(db, customer_id=customer_id)
    return [a.model_dump() for a in alerts]


@app.post("/api/ai/compliance-assistant")
def compliance_assistant(payload: ComplianceQuery, db: Session = Depends(get_db)):
    return ai_service.compliance_assistant(db, payload.question)


@app.get("/api/ai/data-discovery")
def data_discovery(db: Session = Depends(get_db)):
    return ai_service.data_discovery_scan(db)


@app.get("/api/ai/digital-twin/{customer_id}")
def digital_twin(customer_id: int, db: Session = Depends(get_db)):
    result = ai_service.digital_twin(db, customer_id)
    if not result:
        raise HTTPException(status_code=404, detail="Customer not found")
    return result.model_dump()


@app.get("/api/ai/purpose-template/{purpose}")
def purpose_template(purpose: str):
    return {"purpose": purpose, "notice": ai_service.suggest_purpose_notice(purpose)}


if __name__ == "__main__":
    import uvicorn

    print("Starting DPDP Consent Management Platform...")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
