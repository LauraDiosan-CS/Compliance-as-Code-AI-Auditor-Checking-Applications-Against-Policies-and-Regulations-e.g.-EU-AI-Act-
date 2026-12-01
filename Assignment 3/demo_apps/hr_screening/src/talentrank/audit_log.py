"""Decision log: one JSON line per automated screening decision."""
import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger("talentrank.decisions")


def log_decision(application: dict, score: float, decision: str, model_version: str) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "job_id": application["job_id"],
        "applicant_email": application["email"],
        "applicant_name": application["full_name"],
        "score": round(score, 4),
        "decision": decision,
        "model_version": model_version,
    }
    logger.info(json.dumps(record))
