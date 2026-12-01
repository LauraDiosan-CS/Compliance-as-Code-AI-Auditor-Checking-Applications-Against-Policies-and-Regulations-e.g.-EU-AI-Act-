"""Policy ingestion: regulatory texts, internal policies and checklists / control frameworks.

- Regulatory text in Markdown: "## Article 14 ..." headings, numbered paragraphs "4. ..." and points "(d) ..."
  become clauses "Art. 14(4)(d)"; a point carries the paragraph's introductory words so it reads on its own.
  Unnumbered subparagraphs continue the previous clause, and roman-numeral sub-points ("(i)", "(ii)", ...)
  stay inside their point's clause (they are often exceptions, as in Art. 5(1)(h)).
- Internal policies: items that start with a bold identifier ("- **RAI-03** ...") keep that identifier.
- Other Markdown/text: normative sentences (must / shall / should / required ...) under a heading.
- YAML / JSON checklists: a list of `controls` (or `requirements`) with id, requirement text and optional
  `rules`, `applies_to`, `kind`, `search_hints`.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import yaml

from .models import PolicyClause, PolicyDocument

_ARTICLE_RE = re.compile(r"^#{1,6}\s*(?:Article|Art\.)\s+(\d+[a-z]?)\b\s*(?:[-—–:.]\s*)?(.*)$", re.I)
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_PARAGRAPH_RE = re.compile(r"^(\d+)\.\s+(.*)$")
_POINT_RE = re.compile(r"^\(([a-z]{1,2}|[ivx]{3,5})\)\s+(.*)$")
_ROMAN = ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii")
_EXPLICIT_RE = re.compile(
    r"^(?:[-*+]\s+)?\*\*\[?([A-Za-z][A-Za-z0-9]*(?:[-_.][A-Za-z0-9]+)+)\]?\*\*\s*[:.\-—–]?\s*(.+)$"
)
_LIST_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+(.*)$")
_NORMATIVE_RE = re.compile(r"\b(must|shall|should|required|is prohibited|are prohibited|never|may not|is not allowed)\b", re.I)


def _is_subpoint(label: str, point: dict | None) -> bool:
    """Roman-numeral sub-points ("(i)", "(ii)", ...) follow a lettered point that introduces them with a colon,
    e.g. Art. 5(1)(h). Otherwise "(i)" is simply the ninth lettered point."""
    if point is None or label not in _ROMAN:
        return False
    previous = point.get("roman")
    if previous is not None:
        return _ROMAN.index(label) == _ROMAN.index(previous) + 1
    return label == "i" and point["text"].rstrip().endswith(":")


def _parse_markdown(text: str) -> tuple[str, list[PolicyClause]]:
    title = ""
    records: list[dict] = []
    article: str | None = None
    heading = ""
    paragraph: str | None = None
    intro: str | None = None
    current: dict | None = None  # clause receiving the lines of the current block of text
    last: dict | None = None  # latest clause of the current article: unnumbered subparagraphs continue it
    point: dict | None = None  # latest lettered point of the current paragraph
    generic_counter: dict[str, int] = {}

    def add(record: dict) -> dict:
        records.append(record)
        return record

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            current = None
            continue
        if line.startswith("#"):
            current = last = point = None
            article_match = _ARTICLE_RE.match(line)
            heading_match = _HEADING_RE.match(line)
            if article_match:
                article = article_match.group(1)
                heading = f"Article {article}" + (f" — {article_match.group(2).strip()}" if article_match.group(2) else "")
            elif heading_match:
                if heading_match.group(1) == "#" and not title:
                    title = heading_match.group(2)
                article = None
                heading = heading_match.group(2)
            paragraph, intro = None, None
            continue
        if article is not None:
            paragraph_match = _PARAGRAPH_RE.match(line)
            point_match = _POINT_RE.match(line)
            if paragraph_match:
                paragraph, intro, point = paragraph_match.group(1), None, None
                current = last = add({"id": f"Art. {article}({paragraph})", "heading": heading,
                                      "text": paragraph_match.group(2), "kind": "paragraph"})
            elif point_match and _is_subpoint(point_match.group(1), point):
                # Sub-points stay in their point's clause: they can be exceptions (Art. 5(1)(h)), not obligations.
                point["roman"] = point_match.group(1)
                point["text"] += f" ({point_match.group(1)}) {point_match.group(2)}"
                current = last = point
            elif point_match and len(point_match.group(1)) <= 2:
                if point is None and last is not None and last["kind"] in ("paragraph", "article"):
                    intro = last["text"]  # the text before the first point only introduces the points
                    records[:] = [r for r in records if r is not last]
                prefix = f"Art. {article}({paragraph})" if paragraph else f"Art. {article}"
                letter = point_match.group(1)
                body = f"({letter}) {point_match.group(2)}"
                current = last = point = add({"id": f"{prefix}({letter})", "heading": heading,
                                              "text": f"{intro} {body}" if intro else body, "kind": "point"})
            elif current is not None or last is not None:
                target = current if current is not None else last
                target["text"] += " " + line
                current = target
            else:
                current = last = add({"id": f"Art. {article}", "heading": heading, "text": line, "kind": "article"})
            continue
        explicit = _EXPLICIT_RE.match(line)
        if explicit:
            current = add({"id": explicit.group(1), "heading": heading, "text": explicit.group(2)})
            continue
        listed = _LIST_RE.match(line)
        if listed or current is None:
            current = None
            body = listed.group(1) if listed else line
            if _NORMATIVE_RE.search(body):
                section = heading or "Policy"
                generic_counter[section] = generic_counter.get(section, 0) + 1
                current = add({"id": f"{section} ¶{generic_counter[section]}", "heading": heading, "text": body,
                               "origin": "generic"})
            continue
        current["text"] += " " + line
    records = [r for r in records if r["text"].strip()]
    # A document that numbers its clauses (articles or explicit ids) uses prose only for context.
    if any(r.get("origin") != "generic" for r in records):
        records = [r for r in records if r.get("origin") != "generic"]
    clauses = [PolicyClause(clause_id=r["id"], heading=r["heading"], text=r["text"].strip()) for r in records]
    return title, clauses


def _parse_structured(data: dict) -> tuple[str, list[PolicyClause], list[dict]]:
    items = data.get("controls") or data.get("requirements") or []
    clauses, structured = [], []
    for item in items:
        clause_id = str(item["id"])
        text = item.get("requirement") or item.get("text") or item.get("description") or ""
        clauses.append(PolicyClause(clause_id=clause_id, heading=item.get("title", ""), text=text))
        structured.append({
            "clause_id": clause_id,
            "title": item.get("title", clause_id),
            "text": text,
            "rule_ids": list(item.get("rules", [])),
            "applies_to": list(item.get("applies_to", [])),
            "kind": item.get("kind", "obligation"),
            "search_hints": list(item.get("search_hints", [])),
        })
    return str(data.get("title", "")), clauses, structured


def load_policy(path: str | Path) -> PolicyDocument:
    path = Path(path)
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    suffix = path.suffix.lower()
    structured = None
    if suffix in (".yaml", ".yml", ".json"):
        data = json.loads(text) if suffix == ".json" else yaml.safe_load(text)
        title, clauses, structured = _parse_structured(data or {})
        fmt = "json" if suffix == ".json" else "yaml"
    else:
        title, clauses = _parse_markdown(text)
        fmt = "markdown" if suffix in (".md", ".markdown") else "text"
    ids = [c.clause_id for c in clauses]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise ValueError(f"{path}: duplicate clause ids {duplicates}")
    if not clauses:
        raise ValueError(f"{path}: no policy clauses found")
    return PolicyDocument(
        name=path.stem, path=str(path), sha256=hashlib.sha256(raw).hexdigest(), format=fmt,
        title=title or path.stem, clauses=clauses, structured_requirements=structured,
    )
