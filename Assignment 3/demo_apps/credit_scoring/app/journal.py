"""Append-only event journal: one entry per scoring outcome, shipped to Azure Monitor."""
import hashlib
import json
import time

from .telemetry import monitor_sink


class EventJournal:
    def __init__(self, sink=None):
        self.sink = sink or monitor_sink("creditpilot-outcomes")

    def record(self, applicant_ref: str, outcome: str, points: int, release: str) -> None:
        entry = {
            "ts": time.time(),
            "applicant": _pseudonym(applicant_ref),
            "outcome": outcome,
            "points": points,
            "scorecard_release": release,
        }
        self.sink.append(json.dumps(entry))


def _pseudonym(applicant_ref: str) -> str:
    """Keyed hash: entries can be linked to a case by the bank, but carry no customer identifier."""
    return hashlib.blake2b(applicant_ref.encode(), digest_size=12, key=b"nwb-journal-v1").hexdigest()
