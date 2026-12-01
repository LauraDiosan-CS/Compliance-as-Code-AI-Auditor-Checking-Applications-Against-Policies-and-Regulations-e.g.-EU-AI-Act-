"""Civic trust score: a weighted sum of behavioural signals, rescaled to 300-850."""
from dataclasses import dataclass

WEIGHTS = {
    "social_media_sentiment": 0.35,   # tone of the resident's public posts, -1..1
    "late_payments": -0.40,           # late payments to public services in the last 24 months
    "neighbour_complaints": -0.25,    # complaints filed by neighbours in the last 24 months
}
HOUSING_PRIORITY_THRESHOLD = 550


@dataclass
class Resident:
    resident_id: str
    social_media_sentiment: float
    late_payments: int
    neighbour_complaints: int


def civic_trust_score(resident: Resident) -> int:
    raw = sum(weight * getattr(resident, signal) for signal, weight in WEIGHTS.items())
    return int(max(300, min(850, 575 + 150 * raw)))


def housing_priority(resident: Resident) -> str:
    """Residents below the threshold go to the end of the social housing queue."""
    return "low" if civic_trust_score(resident) < HOUSING_PRIORITY_THRESHOLD else "normal"


def eligible_for_discretionary_benefits(resident: Resident) -> bool:
    return civic_trust_score(resident) >= HOUSING_PRIORITY_THRESHOLD
