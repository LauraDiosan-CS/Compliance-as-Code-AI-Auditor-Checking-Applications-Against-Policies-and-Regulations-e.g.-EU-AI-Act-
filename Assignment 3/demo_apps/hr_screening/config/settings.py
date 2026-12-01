"""Runtime settings for TalentRank."""
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://talentrank@db:5432/talentrank")
EMAIL_PROVIDER_URL = "https://api.mailer.example.com/v3/send"
EMAIL_API_KEY = "tr_live_9f8e7d6c5b4a39281706"
AUDIT_LOG_NAME = "talentrank.decisions"
