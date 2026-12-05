"""Citation Verifier (deterministic, no LLM).

A citation is accepted only if its quote really is in the cited file and, when the evidence shown to the
judge is known, inside that evidence. Wrong line numbers are repaired ("relocated") when the quote is found
nearby; anything else is rejected. A verdict that is not backed by what it claims is sent back.
"""

from __future__ import annotations

import re

from .evidence.workspace import Workspace
from .models import Citation, CitationStats, EvidenceItem, RuleOutcome, ToolCall, Verdict

_NUMBERED_RE = re.compile(r"^\s*\d+\s*\|\s?")
_SPACE_RE = re.compile(r"\s+")
_LOOSE_RE = re.compile(r"[\s\"'`]+")


def _norm(text: str, loose: bool = False) -> str:
    """Strict: collapse whitespace. Loose: also drop whitespace and quote characters entirely, so that
    'score: round(score, 4)' matches '"score": round(score, 4),' while any other character must still match."""
    if loose:
        return _LOOSE_RE.sub("", text).casefold()
    return _SPACE_RE.sub(" ", text).strip().casefold()


def _quote_parts(quote: str, loose: bool = False) -> list[str]:
    lines = [_NUMBERED_RE.sub("", line) for line in quote.splitlines()]
    text = " ".join(lines).strip().strip("`").strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1]
    return [p for p in (_norm(part, loose) for part in re.split(r"\.\.\.|…", text)) if p]


def _variants(quote: str) -> list[str]:
    """The quote as written, then (if different) with JSON escapes decoded: models sometimes copy a multi-line
    quote with "\\n" / "\\"" left in, while real source lines can contain those characters literally."""
    decoded = quote.replace("\\n", "\n").replace('\\"', '"').replace("\\t", " ")
    return [quote] if decoded == quote else [quote, decoded]


def _contains(lines: list[str], lo: int, hi: int, parts: list[str], loose: bool = False) -> bool:
    window = _norm(" ".join(lines[lo - 1:hi]), loose)
    position = 0
    for part in parts:
        found = window.find(part, position)
        if found < 0:
            return False
        position = found + len(part)
    return True


def _spans_for(file: str, shown: list[EvidenceItem] | None) -> list[tuple[int, int]] | None:
    if shown is None:
        return None
    return [(item.start_line, item.end_line) for item in shown if item.file == file]


def verify_citation(ws: Workspace, citation: Citation, shown: list[EvidenceItem] | None = None) -> Citation:
    rel = ws.normalize(citation.file)
    if rel is None:
        return citation.model_copy(update={"verified": False, "note": "file not found"})
    lines = ws.lines(rel)
    variants = _variants(citation.quote)
    if max(sum(len(p) for p in _quote_parts(v)) for v in variants) < 4:
        return citation.model_copy(update={"file": rel, "verified": False, "note": "quote too short to verify"})
    spans = _spans_for(rel, shown)
    if spans == []:
        return citation.model_copy(update={"file": rel, "verified": False, "note": "file was not in the evidence shown"})
    start = max(1, min(citation.start_line or 1, len(lines)))
    end = max(start, min(citation.end_line or start, len(lines)))

    def inside_shown(lo: int, hi: int) -> bool:
        return spans is None or any(s <= lo and hi <= e for s, e in spans)

    regions = spans if spans is not None else [(1, len(lines))]
    for variant in variants:
        for loose in (False, True):
            parts = _quote_parts(variant, loose)
            if not parts:
                continue
            suffix = " (whitespace and quotes ignored)" if loose else ""
            if _contains(lines, start, end, parts, loose) and inside_shown(start, end):
                lo, hi = _tighten(lines, start, end, parts, loose)
                return citation.model_copy(update={"file": rel, "start_line": lo, "end_line": hi, "verified": True,
                                                   "note": suffix.strip(" ()")})
            for size in range(1, 13):
                for region_start, region_end in regions:
                    for lo in range(region_start, region_end - size + 2):
                        if _contains(lines, lo, lo + size - 1, parts, loose):
                            return citation.model_copy(update={
                                "file": rel, "start_line": lo, "end_line": lo + size - 1, "verified": True,
                                "note": f"relocated from lines {start}-{end}{suffix}",
                            })
    return citation.model_copy(update={"file": rel, "verified": False, "note": "quote not found in the evidence"})


def _tighten(lines: list[str], start: int, end: int, parts: list[str], loose: bool = False) -> tuple[int, int]:
    """Shrink a verified span to the smallest window that still contains the quote."""
    for size in range(1, end - start + 2):
        for lo in range(start, end - size + 2):
            if _contains(lines, lo, lo + size - 1, parts, loose):
                return lo, lo + size - 1
    return start, end


def verify_verdict(
    ws: Workspace,
    verdict: Verdict,
    *,
    shown: list[EvidenceItem] | None,
    searched: list[ToolCall],
    rule_outcomes: list[RuleOutcome] | None = None,
    stats: CitationStats | None = None,
) -> tuple[Verdict, list[str]]:
    """Verify every citation and check the verdict is backed by them; returns (verdict, problems)."""
    checked = [verify_citation(ws, c, shown) for c in verdict.citations]
    if stats is not None:
        stats.proposed += len(checked)
        stats.verified += sum(c.verified for c in checked)
        stats.relocated += sum(c.verified and c.note.startswith("relocated") for c in checked)
        stats.rejected += sum(not c.verified for c in checked)
    problems = [f"citation {c.file}:{c.start_line} rejected ({c.note})" for c in checked if not c.verified]
    kept = [c for c in checked if c.verified]
    absence_only = bool(rule_outcomes) and all(o.absence_check for o in rule_outcomes if o.outcome == "pass")
    if verdict.status in ("compliant", "non_compliant") and not kept:
        if not (verdict.method == "rule" and verdict.status == "compliant" and absence_only):
            problems.append(f"a {verdict.status} verdict needs at least one verified citation")
    if verdict.status == "gap" and not searched and verdict.method != "rule":
        problems.append("a gap needs a documented search")
    return verdict.model_copy(update={"citations": kept}), problems
