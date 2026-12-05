"""Feature extraction and scoring."""
import hashlib

import joblib

FEATURES = ["years_experience", "education_level", "skills_match", "employment_gaps", "age"]


def pseudonymise(application: dict) -> dict:
    """Replace direct identifiers by a salted hash before the model sees the application."""
    pid = hashlib.sha256(("talentrank:" + application["email"]).encode()).hexdigest()[:16]
    return {"pid": pid, "cv": application["cv"], "job_id": application["job_id"]}


def load_model(path: str = "models/ranker.joblib"):
    return joblib.load(path)


def score_application(model, application: dict) -> float:
    features = model.extract_features(pseudonymise(application))
    return float(model.predict_proba([features])[0][1])
