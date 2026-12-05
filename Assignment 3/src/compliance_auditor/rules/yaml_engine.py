"""Structural YAML rules: a small declarative DSL for checks on files, sections, patterns and values.

    check:
      file_exists: ["MODEL_CARD.md", "docs/model_card.md"]
      sections_present: {files: [...], sections: ["Intended use", "Limitations"]}
      pattern_present: {files: [...], pattern: "<regex>"}
      pattern_absent:  {files: [...], pattern: "<regex>", exclude: [...]}
      values_equal: {left: {files: [...], regex: "version: (?P<value>\\S+)"}, right: {files: [...], yaml_path: "model.version"}}
      all_of: [{<check>: ...}, ...]
"""

from __future__ import annotations

import re

from ..evidence.iac import yaml_documents
from ..evidence.workspace import Workspace
from ..models import Citation, RuleOutcome
from .catalog import Rule


def _cite(ws: Workspace, rel: str, line: int) -> Citation:
    text = ws.lines(rel)[line - 1].strip()
    return Citation(file=rel, start_line=line, end_line=line, quote=text)


def _first_text_line(ws: Workspace, rel: str) -> int:
    for number, line in enumerate(ws.lines(rel), 1):
        if line.strip():
            return number
    return 1


def _files(ws: Workspace, spec, exclude=None) -> list[str]:
    patterns = spec if isinstance(spec, list) else [spec]
    excluded = set(ws.match(exclude)) if exclude else set()
    return [f for f in ws.match(patterns) if f not in excluded]


def _file_exists(ws, spec):
    patterns = spec.get("any_of", spec) if isinstance(spec, dict) else spec
    found = [f for f in _files(ws, patterns) if ws.lines(f)]
    if found:
        return "pass", f"found {', '.join(found[:3])}", [_cite(ws, found[0], _first_text_line(ws, found[0]))]
    return "fail", f"none of {patterns} exists", []


def _sections_present(ws, spec):
    files = [f for f in _files(ws, spec["files"]) if ws.lines(f)]
    if not files:
        return "fail", f"document missing (looked for {spec['files']})", []
    rel = files[0]
    headings = [(n, line) for n, line in enumerate(ws.lines(rel), 1) if re.match(r"^\s*(#{1,6}\s|\*\*)", line)]
    found, missing = [], []
    for section in spec["sections"]:
        options = section if isinstance(section, list) else [section]
        hit = next((n for n, line in headings if any(o.lower() in line.lower() for o in options)), None)
        (found if hit else missing).append((" / ".join(options), hit))
    citations = [_cite(ws, rel, n) for _, n in found[:4]]
    if missing:
        names = ", ".join(s for s, _ in missing)
        return "fail", f"{rel} lacks section(s): {names}", citations or [_cite(ws, rel, _first_text_line(ws, rel))]
    return "pass", f"{rel} has all required sections", citations


def _matches(ws, files, pattern):
    regex = re.compile(pattern, re.I | re.M)
    return [(rel, n) for rel in files for n, line in enumerate(ws.lines(rel), 1) if regex.search(line)]


def _pattern_present(ws, spec):
    hits = _matches(ws, _files(ws, spec["files"], spec.get("exclude")), spec["pattern"])
    if hits:
        return "pass", f"{len(hits)} matching line(s)", [_cite(ws, rel, n) for rel, n in hits[:3]]
    return "fail", f"no line matches /{spec['pattern']}/ in {spec['files']}", []


def _pattern_absent(ws, spec):
    files = _files(ws, spec["files"], spec.get("exclude"))
    hits = _matches(ws, files, spec["pattern"])
    if hits:
        return "fail", f"{len(hits)} forbidden match(es)", [_cite(ws, rel, n) for rel, n in hits[:5]]
    return "pass", f"no forbidden match in {len(files)} file(s)", []


def _extract(ws, side):
    for rel in _files(ws, side["files"]):
        if "regex" in side:
            regex = re.compile(side["regex"], re.I)
            for number, line in enumerate(ws.lines(rel), 1):
                match = regex.search(line)
                if match:
                    value = match.groupdict().get("value", match.group(match.lastindex or 0))
                    return str(value).strip(), rel, number
        elif "yaml_path" in side:
            keys = tuple(side["yaml_path"].split("."))
            for data, line_map, _, _ in yaml_documents(ws.text(rel)):
                node = data
                for key in keys:
                    node = node.get(key) if isinstance(node, dict) else None
                if node is not None:
                    return str(node).strip(), rel, line_map.get(keys, 1)
    return None


def _values_equal(ws, spec):
    left, right = _extract(ws, spec["left"]), _extract(ws, spec["right"])
    if left is None or right is None:
        return "inconclusive", "one of the compared values was not found", []
    citations = [_cite(ws, left[1], left[2]), _cite(ws, right[1], right[2])]
    if left[0].lstrip("v") == right[0].lstrip("v"):
        return "pass", f"{left[1]} and {right[1]} agree ({left[0]})", citations
    return "fail", f"{left[1]} says {left[0]!r} but {right[1]} says {right[0]!r}", citations


CHECKS = {
    "file_exists": _file_exists,
    "sections_present": _sections_present,
    "pattern_present": _pattern_present,
    "pattern_absent": _pattern_absent,
    "values_equal": _values_equal,
}


def _run_check(ws: Workspace, check: dict):
    if "all_of" in check:
        parts = [_run_check(ws, sub) for sub in check["all_of"]]
        citations = [c for _, _, cs in parts for c in cs]
        messages = "; ".join(m for _, m, _ in parts)
        if any(o == "fail" for o, _, _ in parts):
            return "fail", messages, [c for o, _, cs in parts if o == "fail" for c in cs] or citations
        if all(o == "pass" for o, _, _ in parts):
            return "pass", messages, citations
        return "inconclusive", messages, citations
    (kind, spec), = check.items()
    if kind not in CHECKS:
        raise ValueError(f"unknown YAML check {kind!r}")
    return CHECKS[kind](ws, spec)


def evaluate_yaml_rule(rule: Rule, ws: Workspace) -> RuleOutcome:
    base = {"rule_id": rule.id, "engine": "yaml", "on_fail": rule.on_fail, "absence_check": rule.absence_check}
    try:
        outcome, message, citations = _run_check(ws, rule.check or {})
    except Exception as exc:  # a broken rule definition is reported, not fatal
        return RuleOutcome(outcome="error", message=f"{type(exc).__name__}: {exc}", **base)
    return RuleOutcome(outcome=outcome, message=f"{rule.title}: {message}", citations=citations, **base)
