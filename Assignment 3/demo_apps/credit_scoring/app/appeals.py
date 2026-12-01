"""Underwriter decisions on referred cases and applicant appeals."""
from fastapi import APIRouter

from .cases import case_store

router = APIRouter()


@router.post("/cases/{case_id}/overturn")
def overturn_decision(case_id: str, underwriter_id: str, new_outcome: str, justification: str):
    """An underwriter can overturn any automated outcome; the justification is stored with the case."""
    return case_store.set_outcome(case_id, new_outcome, decided_by=underwriter_id, justification=justification)


@router.post("/appeals")
def request_review(case_id: str, applicant_statement: str):
    """Applicants can contest an outcome and give their point of view; an underwriter answers within 5 days."""
    return case_store.open_appeal(case_id, applicant_statement)
