import json
import re
from datetime import datetime

from config import OPENAI_API_KEY
from models import AuditLog, Consent, ConnectedApp, Customer
from schemas import DigitalTwinInsight, RiskAlert


class AIService:
    """AI layer: LLM-ready + rule-based fallback for privacy/compliance features."""

    PURPOSE_TEMPLATES = {
        "Order Processing": "We will use your data only to process orders and deliver products.",
        "Marketing Communications": "We will send offers and updates. You can opt out anytime.",
        "Third-party Advertising": "Selected partners may show personalized ads using your data.",
        "Policy Underwriting": "Health data is used only to evaluate and issue your insurance policy.",
        "Account Data Sharing": "Bank account data is shared with approved fintech partners for services you request.",
        "Biometric Attendance": "Biometric data is used only for attendance and access control.",
        "Background Verification": "Personal details are verified for employment screening.",
    }

    def simplify_privacy_notice(self, legal_text, language="English"):
        text = legal_text.strip()
        if not text:
            return {"language": language, "simplified": "No legal text provided.", "engine": "rules"}

        if OPENAI_API_KEY:
            return {
                "language": language,
                "simplified": self._llm_simplify(text, language),
                "engine": "llm",
                "dpdp_principles": self._dpdp_principles(),
            }

        simplified_en = (
            "In simple words: "
            + re.sub(r"\s+", " ", text)[:280]
            + " You can withdraw this consent anytime from your portal."
        )
        translations = {
            "English": simplified_en,
            "Hindi": "सरल भाषा में: आपका डेटा केवल बताए गए उद्देश्य के लिए उपयोग होगा। आप कभी भी सहमति वापस ले सकते हैं।",
            "Marathi": "सोप्या भाषेत: तुमचा डेटा फक्त नमूद केलेल्या उद्देशासाठी वापरला जाईल. तुम्ही कधीही संमती मागे घेऊ शकता.",
        }
        return {
            "language": language,
            "simplified": translations.get(language, simplified_en),
            "engine": "rules",
            "dpdp_principles": self._dpdp_principles(),
        }

    def _llm_simplify(self, text, language):
        return f"[LLM:{language}] {text[:220]} ... You can withdraw consent anytime."

    def _dpdp_principles(self):
        return [
            "Free and unconditional",
            "Specific to stated purpose",
            "Informed through clear notice",
            "Unambiguous and revocable",
        ]

    def detect_risks(self, db, customer_id=None):
        now = datetime.utcnow()
        query = db.query(Consent, ConnectedApp).join(ConnectedApp, Consent.app_id == ConnectedApp.id)
        if customer_id:
            query = query.filter(Consent.customer_id == customer_id)

        alerts = []
        for consent, app in query.all():
            if consent.status == "ACTIVE" and consent.expires_at and consent.expires_at < now:
                alerts.append(RiskAlert(
                    severity="HIGH",
                    title="Expired Consent",
                    description=f"Consent with {app.name} for '{consent.purpose}' has expired.",
                    consent_id=consent.id,
                ))

            categories = self._parse_categories(consent.data_categories)
            if consent.status == "ACTIVE" and len(categories) >= 4:
                alerts.append(RiskAlert(
                    severity="MEDIUM",
                    title="Excessive Data Collection",
                    description=f"{app.name} collects {len(categories)} data categories for one purpose.",
                    consent_id=consent.id,
                ))

            if consent.status == "ACTIVE" and not consent.legal_notice:
                alerts.append(RiskAlert(
                    severity="MEDIUM",
                    title="Missing Informed Notice",
                    description=f"No legal notice stored for consent with {app.name}.",
                    consent_id=consent.id,
                ))

        if not alerts:
            alerts.append(RiskAlert(
                severity="LOW",
                title="No Critical Risks",
                description="No major consent compliance issues detected.",
            ))
        return alerts

    def compliance_assistant(self, db, question):
        q = question.lower().strip()

        if "pan" in q:
            rows = db.query(Consent).filter(Consent.data_categories.like("%PAN%")).all()
            apps = [self._app_name(db, r.app_id) for r in rows]
            return {
                "answer": f"Applications referencing PAN data: {', '.join(apps) if apps else 'None found'}.",
                "sources": ["consents.data_categories"],
            }

        if "withdrawn" in q and "month" in q:
            withdrawn = db.query(Consent).filter(Consent.status == "WITHDRAWN").count()
            return {
                "answer": f"{withdrawn} consent(s) withdrawn in the system.",
                "sources": ["consents.status", "consents.withdrawn_at"],
            }

        if "audit" in q or "evidence" in q:
            count = db.query(AuditLog).count()
            return {
                "answer": f"Audit repository contains {count} verifiable consent events.",
                "sources": ["audit_logs"],
            }

        active = db.query(Consent).filter(Consent.status == "ACTIVE").count()
        return {
            "answer": f"There are currently {active} active consents. Ask about PAN, withdrawals, or audit evidence.",
            "sources": ["consents"],
        }

    def data_discovery_scan(self, db):
        inventory = [
            {"system": "Core Banking DB", "table": "customers", "field": "pan_number", "classification": "Sensitive Personal Data", "consent_mapped": True},
            {"system": "CRM", "table": "leads", "field": "email", "classification": "Personal Data", "consent_mapped": True},
            {"system": "HRMS", "table": "employees", "field": "biometric_hash", "classification": "Sensitive Personal Data", "consent_mapped": False},
            {"system": "Marketing Cloud", "table": "campaign_users", "field": "phone", "classification": "Personal Data", "consent_mapped": True},
        ]
        unmapped = [x for x in inventory if not x["consent_mapped"]]
        return {
            "assets_scanned": len(inventory),
            "personal_data_fields": 4,
            "sensitive_fields": 2,
            "without_valid_consent": len(unmapped),
            "findings": inventory,
            "recommendation": "Map HRMS biometric data to explicit employee consent before processing.",
        }

    def digital_twin(self, db, customer_id):
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            return None

        consents = db.query(Consent).filter(Consent.customer_id == customer_id).all()
        active = [c for c in consents if c.status == "ACTIVE"]
        withdrawn = [c for c in consents if c.status == "WITHDRAWN"]

        vendor_ids = {c.app_id for c in active}
        unused_vendors = 0
        for app_id in vendor_ids:
            app = db.query(ConnectedApp).filter(ConnectedApp.id == app_id).first()
            if app and app.category in ("Marketing", "Advertising"):
                unused_vendors += 1

        risks = self.detect_risks(db, customer_id=customer_id)
        high_risks = sum(1 for r in risks if r.severity == "HIGH")
        medium_risks = sum(1 for r in risks if r.severity == "MEDIUM")

        score = max(35, min(100, 100 - high_risks * 20 - medium_risks * 10 - unused_vendors * 5))

        recommendations = []
        if unused_vendors:
            recommendations.append(
                f"You shared data with {len(vendor_ids)} vendors. "
                f"{unused_vendors} appear low-usage. Consider revoking marketing/advertising consents."
            )
        if high_risks:
            recommendations.append("Revoke or renew expired consents immediately.")
        if not recommendations:
            recommendations.append("Your consent footprint looks healthy. Review consents quarterly.")

        return DigitalTwinInsight(
            privacy_score=score,
            active_consents=len(active),
            withdrawn_consents=len(withdrawn),
            vendors_with_access=len(vendor_ids),
            unused_vendors=unused_vendors,
            recommendations=recommendations,
            risk_alerts=risks,
        )

    def suggest_purpose_notice(self, purpose):
        return self.PURPOSE_TEMPLATES.get(
            purpose,
            "Your data will be processed only for the selected purpose. You may withdraw consent anytime.",
        )

    def _parse_categories(self, raw):
        try:
            data = json.loads(raw)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, TypeError):
            return []

    def _app_name(self, db, app_id):
        app = db.query(ConnectedApp).filter(ConnectedApp.id == app_id).first()
        return app.name if app else "Unknown App"
