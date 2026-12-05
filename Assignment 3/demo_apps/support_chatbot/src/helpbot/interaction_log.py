"""Interaction log. Personal data is redacted before anything is written."""
import json
import logging
import re
from datetime import datetime, timezone

logger = logging.getLogger("helpbot.interactions")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def redact(text: str) -> str:
    """Remove e-mail addresses and phone numbers before anything is written to the logs."""
    return PHONE_RE.sub("[PHONE]", EMAIL_RE.sub("[EMAIL]", text))


def log_interaction(session_id: str, question: str, answer: str, model_version: str) -> None:
    logger.info(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session": session_id,
        "question": redact(question),
        "answer": redact(answer),
        "model_version": model_version,
    }))
