"""Agent 6 — Critic: checks that the cited lines really support the judge's verdict."""

from __future__ import annotations

from pydantic import BaseModel

from ..models import Requirement, Verdict
from .common import AgentContext, clip

SYSTEM = (
    "You are the Critic of an AI compliance audit team. You check whether the cited lines really support the "
    "judge's verdict on ONE requirement. A verdict is supported when the cited lines, read with their context, show "
    "what the verdict claims. Details that the requirement does not mention are irrelevant. A citation that is only "
    "about the same topic does not support the verdict. Reply with one compact JSON object on a single line and "
    "nothing else."
)

USER = """Requirement {id}: {text}
Verdict: {status}
Judge's rationale: {rationale}

Cited lines and their context (cited lines are marked with >):
{cited}

Is the verdict "{status}" supported by this evidence? Context lines count as evidence too.
JSON format: {{"is_supported": true, "objection": "empty if supported, otherwise what is missing (at most 25 words)"}}"""


# Field names put the decision first: Ollama orders schema properties alphabetically, and a model that writes
# its objection before deciding tends to argue itself into a rejection.
class Critique(BaseModel):
    is_supported: bool
    objection: str


def _merged_windows(ctx: AgentContext, verdict: Verdict, context: int) -> dict[str, list[list[int]]]:
    """Context windows around the citations, sorted and merged per file (files in the order first cited)."""
    raw: dict[str, list[tuple[int, int]]] = {}
    for c in verdict.citations[:6]:
        lines = ctx.ws.lines(c.file)
        raw.setdefault(c.file, []).append((max(1, c.start_line - context), min(len(lines), c.end_line + context)))
    windows: dict[str, list[list[int]]] = {}
    for file, spans in raw.items():
        merged: list[list[int]] = []
        for start, end in sorted(spans):
            if merged and start <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        windows[file] = merged
    return windows


def _cited(ctx: AgentContext, verdict: Verdict, context: int = 6, budget: int = 70) -> str:
    """Cited lines with surrounding context; the context shrinks when the windows would not fit the budget,
    so that every cited line is always shown."""
    for size in (context, 2, 0):
        windows = _merged_windows(ctx, verdict, size)
        if sum(end - start + 1 for spans in windows.values() for start, end in spans) <= budget:
            break
    cited = {(c.file, n) for c in verdict.citations for n in range(c.start_line, c.end_line + 1)}
    blocks, used = [], 0
    for file, spans in windows.items():
        lines = ctx.ws.lines(file)
        for start, end in spans:
            if used >= budget:
                break
            end = min(end, start + budget - used - 1)
            body = "\n".join(f"{'>' if (file, n) in cited else ' '}{n:>4} | {lines[n - 1]}" for n in range(start, end + 1))
            blocks.append(f"{file} (cited lines marked with >)\n{body}")
            used += end - start + 1
    return "\n\n".join(blocks) or "(no citations)"


def critique(ctx: AgentContext, req: Requirement, verdict: Verdict) -> Critique | None:
    """None when no LLM is available (the verdict is then kept as it is)."""
    user = USER.format(
        id=req.id, text=req.text, status=verdict.status, rationale=clip(verdict.rationale, 600), cited=_cited(ctx, verdict)
    )
    return ctx.ask("critic", SYSTEM, user, Critique, max_tokens=120)
