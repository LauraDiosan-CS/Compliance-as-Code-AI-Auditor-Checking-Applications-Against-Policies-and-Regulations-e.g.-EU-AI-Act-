"""BM25 retrieval over chunks of the application (docs split by heading, code by line windows)."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .workspace import Workspace

STOPWORDS = set(
    """a an and are as at be been being but by can could do does for from had has have how if in into is it its
    may might must no not of on or our shall should so such than that the their them then there these they this
    those to under up upon was we were what when where which while who whom why will with within without would
    you your any all each every other also only own same very per via etc ie eg""".split()
)
_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*")
_CAMEL_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_SUFFIXES = ("ations", "ation", "ings", "ing", "ments", "ment", "ers", "er", "ies", "es", "ed", "ly", "s")


def stem(token: str) -> str:
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            base = token[: -len(suffix)]
            if suffix == "ies":
                return base + "y"
            if suffix in ("ing", "ed", "er", "ers") and len(base) > 3 and base[-1] == base[-2] and base[-1] not in "aeiou":
                base = base[:-1]
            return base
    return token


def tokenize(text: str) -> list[str]:
    tokens = []
    for raw in _WORD_RE.findall(text):
        parts = [p for chunk in raw.split("_") for p in _CAMEL_RE.split(chunk) if p]
        for part in parts:
            token = part.lower()
            if len(token) < 2 or token in STOPWORDS:
                continue
            tokens.append(stem(token))
    return tokens


class BM25:
    def __init__(self, documents: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(doc) for doc in documents]
        self.lengths = [len(doc) for doc in documents]
        self.avgdl = (sum(self.lengths) / len(documents)) if documents else 0.0
        df: Counter = Counter()
        for counts in self.tf:
            df.update(counts.keys())
        n = len(documents)
        self.idf = {term: math.log(1 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        terms = set(query)
        out = []
        for counts, length in zip(self.tf, self.lengths):
            score = 0.0
            for term in terms:
                freq = counts.get(term)
                if not freq:
                    continue
                norm = freq + self.k1 * (1 - self.b + self.b * length / (self.avgdl or 1))
                score += self.idf[term] * freq * (self.k1 + 1) / norm
            out.append(score)
        return out


@dataclass
class Chunk:
    file: str
    start_line: int
    end_line: int
    text: str


def chunk_file(ws: Workspace, rel: str, window: int = 40, step: int = 30) -> list[Chunk]:
    lines = ws.lines(rel)
    if not lines:
        return []
    chunks = []
    if ws.kind(rel) in ("docs", "adr"):
        starts = [i for i, line in enumerate(lines) if line.lstrip().startswith("#")] or [0]
        if starts[0] != 0:
            starts.insert(0, 0)
        bounds = list(zip(starts, starts[1:] + [len(lines)]))
        for lo, hi in bounds:
            for sub in range(lo, hi, window):
                end = min(hi, sub + window)
                text = "\n".join(lines[sub:end])
                if text.strip():
                    chunks.append(Chunk(rel, sub + 1, end, text))
    else:
        for lo in range(0, len(lines), step):
            hi = min(len(lines), lo + window)
            text = "\n".join(lines[lo:hi])
            if text.strip():
                chunks.append(Chunk(rel, lo + 1, hi, text))
            if hi == len(lines):
                break
    return chunks


class ChunkIndex:
    def __init__(self, ws: Workspace):
        self.ws = ws
        self.chunks: list[Chunk] = [c for f in ws.files for c in chunk_file(ws, f)]
        # The path is part of the indexed text: "docs/privacy_notice.md" matches a query about privacy.
        self.bm25 = BM25([tokenize(c.file.replace("/", " ") + " " + c.text) for c in self.chunks])

    def search(self, query: str, k: int = 5, paths: list[str] | None = None) -> list[tuple[Chunk, float]]:
        allowed = set(self.ws.match(paths)) if paths else None
        scored = [
            (chunk, score)
            for chunk, score in zip(self.chunks, self.bm25.scores(tokenize(query)))
            if score > 0 and (allowed is None or chunk.file in allowed)
        ]
        scored.sort(key=lambda pair: -pair[1])
        return scored[:k]
