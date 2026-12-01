"""CreditPilot API: consumer-loan pre-assessment for Northwind Bank branches."""
from fastapi import FastAPI

from .appeals import router as appeals_router
from .journal import EventJournal
from .operations import automated_scoring_suspended
from .scorecard import Scorecard

api = FastAPI(title="CreditPilot")
api.include_router(appeals_router)
scorecard = Scorecard.load()
journal = EventJournal()


@api.post("/assessments")
def assess(application: dict):
    if automated_scoring_suspended():
        return {"outcome": "manual_underwriting", "reason": "automated scoring suspended by operations"}
    result = scorecard.evaluate(application)
    outcome = "pre_approve" if result.points >= scorecard.cutoff else "refer"
    journal.record(application["applicant_ref"], outcome, result.points, scorecard.release)
    # Nothing is declined here: "refer" places the case in the underwriter queue, where a person decides.
    return {"outcome": outcome, "points": result.points, "reasons": result.top_reasons}
