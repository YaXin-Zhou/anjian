import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://anjian_app:changeme@postgres:5432/anjian",
)
UPLOADS_DIR = os.getenv("UPLOADS_DIR", "/app/uploads")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM = os.getenv("SMTP_FROM")

MAX_INSTALLMENTS = 12
CLOSE_TOLERANCE_RMB = 0.01
OVERDUE_ESCALATION_DAYS = [1, 3, 7, 15, 30]
