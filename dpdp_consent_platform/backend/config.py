import os
from dotenv import load_dotenv

load_dotenv()

DEV_SQLITE_FALLBACK = os.getenv("DEV_SQLITE_FALLBACK", "0") == "1"

if DEV_SQLITE_FALLBACK:
    DATABASE_URL = "sqlite:///./consent_dev.db"
else:
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql://dpdp_user:dpdp_pass@localhost:5432/dpdp_consent",
    )
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://dpdp:dpdp_pass@localhost:5672/")
CONSENT_QUEUE = os.getenv("CONSENT_QUEUE", "consent.events")
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
