"""Keyword retrieval over the FAQ corpus (one passage per paragraph)."""
from pathlib import Path

FAQ_DIR = Path(__file__).resolve().parents[2] / "faq"


def top_faq_passages(question: str, k: int = 4) -> list[str]:
    words = {w.lower() for w in question.split() if len(w) > 3}
    passages = [p for f in sorted(FAQ_DIR.glob("*.md")) for p in f.read_text().split("\n\n") if p.strip()]
    ranked = sorted(passages, key=lambda p: -sum(w in p.lower() for w in words))
    return ranked[:k]
