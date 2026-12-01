"""Tools of the Evidence Investigator.

Each call returns an observation (text for the model) plus the evidence items it surfaced. Every item is
registered in an `EvidenceLedger` with an id (E1, E2, ...); the judge can only cite ledger items, so a
citation always points at lines a tool really read.
"""

from __future__ import annotations

import re

from ..models import EvidenceItem, ToolCall
from .iac import IaCModel, summarize_resources
from .search import ChunkIndex
from .workspace import Workspace

TOOL_DESCRIPTIONS = """\
- grep: {"pattern": "<regex>", "path": "<dir/ or file, optional>"}  case-insensitive search, returns matching lines
- read_file: {"path": "<file>", "start": <line>, "end": <line>}  read up to 80 lines of a file
- search_docs: {"query": "<words>", "path": "<dir/, optional>"}  ranked search over docs, code and config
- list_files: {"path": "<dir/, optional>"}  list files with their kind (python, terraform, docs, adr ...)
- parse_iac: {"path": "<dir/ or file, optional>"}  list Terraform resources, Kubernetes objects, Dockerfiles
- finish: {"evidence_ids": ["E1", ...]}  stop searching and hand the selected evidence to the judge"""


class EvidenceLedger:
    def __init__(self):
        self.items: dict[str, EvidenceItem] = {}
        self._spans: dict[tuple[str, int, int], str] = {}

    def add(self, file: str, start: int, end: int, text: str, tool: str, score: float | None = None) -> EvidenceItem:
        key = (file, start, end)
        if key in self._spans:
            return self.items[self._spans[key]]
        item = EvidenceItem(
            id=f"E{len(self.items) + 1}", file=file, start_line=start, end_line=end, text=text, tool=tool,
            score=None if score is None else round(score, 3),
        )
        self.items[item.id] = item
        self._spans[key] = item.id
        return item

    def get(self, ref: str) -> EvidenceItem | None:
        match = re.search(r"(\d+)", str(ref))
        return self.items.get(f"E{match.group(1)}") if match else None


def render_item(item: EvidenceItem, max_lines: int = 40) -> str:
    lines = item.text.splitlines()
    body = "\n".join(f"{item.start_line + i:>4} | {line}" for i, line in enumerate(lines[:max_lines]))
    more = f"\n     ... ({len(lines) - max_lines} more lines)" if len(lines) > max_lines else ""
    return f"[{item.id}] {item.file} lines {item.start_line}-{item.end_line}\n{body}{more}"


def visible_part(item: EvidenceItem, max_lines: int) -> EvidenceItem:
    """The lines of `item` that `render_item(item, max_lines)` actually displays."""
    lines = item.text.splitlines()
    if len(lines) <= max_lines:
        return item
    return item.model_copy(update={"end_line": item.start_line + max_lines - 1, "text": "\n".join(lines[:max_lines])})


def _compile(pattern: str) -> re.Pattern:
    try:
        return re.compile(pattern, re.I)
    except re.error:
        return re.compile(re.escape(pattern), re.I)


class Toolbox:
    def __init__(self, ws: Workspace, index: ChunkIndex, iac: IaCModel, ledger: EvidenceLedger, max_chars: int = 2400):
        self.ws, self.index, self.iac, self.ledger = ws, index, iac, ledger
        self.max_chars = max_chars

    def run(self, tool: str, args: dict) -> tuple[str, list[EvidenceItem], ToolCall]:
        handlers = {
            "grep": lambda: self.grep(args.get("pattern", ""), args.get("path", "")),
            "read_file": lambda: self.read_file(args.get("path", ""), args.get("start", 1), args.get("end")),
            "search_docs": lambda: self.search_docs(args.get("query", ""), args.get("path", "")),
            "list_files": lambda: self.list_files(args.get("path", "")),
            "parse_iac": lambda: self.parse_iac(args.get("path", "")),
        }
        if tool not in handlers:
            observation, items, summary = f"error: unknown tool {tool!r}", [], "unknown tool"
        else:
            try:
                observation, items, summary = handlers[tool]()
            except Exception as exc:  # a bad argument from the model must not end the investigation
                observation, items, summary = f"error: {type(exc).__name__}: {exc}", [], "error"
        clean_args = {k: v for k, v in args.items() if v not in ("", None, [], 0)}
        if len(observation) > self.max_chars:
            observation = observation[: self.max_chars] + "\n... (truncated)"
        return observation, items, ToolCall(tool=tool, args=clean_args, summary=summary)

    def grep(self, pattern: str, path: str = "", max_hits: int = 10, context: int = 2):
        if not pattern.strip():
            return "error: empty pattern", [], "empty pattern"
        regex = _compile(pattern)
        files = self.ws.match([path]) if path else self.ws.files
        hits: list[tuple[str, int]] = []
        for rel in files:
            for number, line in enumerate(self.ws.lines(rel), 1):
                if regex.search(line):
                    hits.append((rel, number))
        shown = hits[:max_hits]
        items, out_lines = [], []
        for rel, number in shown:
            lines = self.ws.lines(rel)
            start, end = max(1, number - context), min(len(lines), number + context)
            item = self.ledger.add(rel, start, end, "\n".join(lines[start - 1:end]), "grep")
            items.append(item)
            out_lines.append(f"[{item.id}] {rel}:{number}: {lines[number - 1].strip()[:160]}")
        n_files = len({rel for rel, _ in hits})
        summary = f"{len(hits)} matching lines in {n_files} files"
        header = f"grep /{pattern}/ in {path or 'all files'}: {summary}" + (
            f" (showing {len(shown)})" if len(hits) > len(shown) else ""
        )
        return "\n".join([header] + out_lines), items, summary

    def read_file(self, path: str, start=1, end=None, max_lines: int = 80):
        rel = self.ws.normalize(path)
        if rel is None:
            return f"error: no such file {path!r}", [], "file not found"
        lines = self.ws.lines(rel)
        start = max(1, int(start or 1))
        if start > len(lines):  # models sometimes emit absurd line numbers: read from the top instead
            start, end = 1, None
        end = min(len(lines), int(end) if end and int(end) >= start else start + max_lines - 1, start + max_lines - 1)
        item = self.ledger.add(rel, start, end, "\n".join(lines[start - 1:end]), "read_file")
        return render_item(item, max_lines=max_lines), [item], f"read {rel}:{start}-{end}"

    def search_docs(self, query: str, path: str = "", k: int = 5, whole_doc_lines: int = 60):
        if not query.strip():
            return "error: empty query", [], "empty query"
        results = self.index.search(query, k=k, paths=[path] if path else None)
        items, blocks = [], []
        for chunk, score in results:
            start, end, text = chunk.start_line, chunk.end_line, chunk.text
            lines = self.ws.lines(chunk.file)
            # A matching section of a short document (data statement, model card, ADR) comes with the whole
            # document: the decisive section is often a neighbour that shares no words with the query.
            if self.ws.kind(chunk.file) in ("docs", "adr") and len(lines) <= whole_doc_lines:
                start, end, text = 1, len(lines), "\n".join(lines)
            item = self.ledger.add(chunk.file, start, end, text, "search_docs", score)
            if item not in items:
                items.append(item)
                blocks.append(render_item(item, max_lines=8))
        summary = f"{len(results)} ranked chunks"
        return "\n".join([f"search_docs {query!r}: {summary}"] + blocks), items, summary

    def list_files(self, path: str = ""):
        files = self.ws.match([path]) if path else self.ws.files
        listing = [f"{f} ({self.ws.kind(f)})" for f in files[:80]]
        return "\n".join([f"{len(files)} files under {path or '/'}"] + listing), [], f"{len(files)} files"

    def parse_iac(self, path: str = ""):
        summary_lines = summarize_resources(self.iac, self.ws, path)
        items = []
        allowed = set(self.ws.match([path])) if path else None
        for res in self.iac.resources + self.iac.k8s_objects:
            if allowed is not None and res["file"] not in allowed:
                continue
            lines = self.ws.lines(res["file"])
            start, end = res["start_line"], min(res["end_line"], res["start_line"] + 29)
            items.append(self.ledger.add(res["file"], start, end, "\n".join(lines[start - 1:end]), "parse_iac"))
        text = "\n".join(summary_lines) or "no Terraform, Kubernetes or Dockerfile found"
        return text, items[:25], f"{len(summary_lines)} IaC objects"
