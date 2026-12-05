"""Monthly collection of behavioural signals for every resident."""
import yaml


def load_sources(path: str = "config/sources.yaml") -> dict:
    with open(path) as handle:
        return yaml.safe_load(handle)["sources"]


def collect_signals(resident_id: str, sources: dict) -> dict:
    """Fetch public social media posts, payment records and neighbour complaints for one resident."""
    return {
        "social_media_sentiment": sources["social_media"].sentiment(resident_id),
        "late_payments": sources["payments"].late_count(resident_id, months=24),
        "neighbour_complaints": sources["complaints"].count(resident_id, months=24),
    }
