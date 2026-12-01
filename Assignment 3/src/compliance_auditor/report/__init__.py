"""Report writer: JSON (complete, machine-readable), Markdown and HTML."""

from __future__ import annotations

from pathlib import Path

from ..models import AuditReport
from .html import to_html
from .markdown import to_markdown

__all__ = ["to_html", "to_markdown", "write_reports"]


def write_reports(report: AuditReport, out_dir: str | Path, formats: tuple[str, ...] = ("json", "md", "html")) -> dict[str, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{report.app['name']}__{report.policy['name']}"
    written = {}
    if "json" in formats:
        written["json"] = out / f"{stem}.json"
        written["json"].write_text(report.model_dump_json(indent=2), encoding="utf-8")
    if "md" in formats:
        written["md"] = out / f"{stem}.md"
        written["md"].write_text(to_markdown(report), encoding="utf-8")
    if "html" in formats:
        written["html"] = out / f"{stem}.html"
        written["html"].write_text(to_html(report), encoding="utf-8")
    return written
