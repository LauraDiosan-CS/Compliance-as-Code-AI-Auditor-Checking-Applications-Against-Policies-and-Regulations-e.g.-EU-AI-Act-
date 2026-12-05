"""REST API of TalentRank (FastAPI)."""
from fastapi import FastAPI, UploadFile

from .audit_log import log_decision
from .notifications import send_rejection
from .scoring import load_model, score_application

app = FastAPI(title="TalentRank")
model = load_model()
REJECTION_THRESHOLD = model.config["rejection_threshold"]


@app.post("/applications")
async def submit_application(job_id: str, cv: UploadFile, email: str, full_name: str):
    application = {"job_id": job_id, "email": email, "full_name": full_name, "cv": await cv.read()}
    score = score_application(model, application)
    decision = "rejected" if score < REJECTION_THRESHOLD else "shortlisted"
    log_decision(application, score, decision, model.version)
    if decision == "rejected":
        # Rejections are final: the applicant is notified immediately, no recruiter review.
        send_rejection(email, full_name, job_id)
    return {"decision": decision, "score": round(score, 3)}


@app.get("/jobs/{job_id}/shortlist")
async def shortlist(job_id: str, limit: int = 20):
    return {"job_id": job_id, "candidates": model.top_candidates(job_id, limit)}
