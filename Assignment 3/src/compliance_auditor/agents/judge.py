"""Agent 5 — Compliance Judge: verdict on one requirement, backed by exact citations of the evidence shown."""

from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import BaseModel

from ..evidence.tools import EvidenceLedger, render_item, visible_part
from ..models import Citation, EvidenceItem, Requirement, RuleOutcome, RulePlan, ToolCall, Verdict
from .common import AgentContext, clip

SHOWN_LINES = 45  # lines of each evidence item displayed to the judge


def judge_view(evidence: list[EvidenceItem]) -> list[EvidenceItem]:
    """The evidence exactly as the judge sees it; the verifier accepts citations only inside these lines."""
    return [visible_part(item, SHOWN_LINES) for item in evidence]

SYSTEM = (
    "You are the Compliance Judge of an AI compliance audit team. You decide whether ONE requirement is met by the "
    "audited application, using ONLY the evidence shown, and you back every claim with exact citations. "
    "Reply with one compact JSON object on a single line and nothing else."
)

USER = """Requirement {id} ({source}): {text}
Policy text: "{quote}"
How to judge it: {criteria}
{rule_notes}{feedback}
Evidence (each block: [id] file and line range, then numbered lines):
{evidence}

Searches performed:
{searched}

Statuses:
- compliant: the evidence shows that the requirement is met. Cite the lines that show it.
- non_compliant: the evidence shows a violation (a setting, code path or documented decision that contradicts the
  requirement). Cite the violating lines.
- gap: the requirement needs something to exist (a mechanism, document or setting) and the searches found no trace
  of it. No citation needed; say what is missing.
- insufficient_evidence: the evidence is ambiguous, or the requirement cannot be checked from repository artifacts.

For each citation give the evidence id, the line number shown on the left and, in "quote", the exact text of that
one line copied character by character. When the requirement has several parts, cite a line for each part.

JSON format: {{"status": "...", "citations": [{{"evidence_id": "E1", "start_line": 12, "end_line": 12, "quote": "exact text"}}], "rationale": "1-2 sentences", "confidence": 0.8}}"""


class _Cite(BaseModel):
    evidence_id: str
    start_line: int
    end_line: int
    quote: str


class _Reply(BaseModel):
    status: Literal["compliant", "non_compliant", "gap", "insufficient_evidence"]
    citations: list[_Cite]
    rationale: str
    confidence: float


def _rule_notes(outcomes: list[RuleOutcome]) -> str:
    notes = [f"- {o.rule_id}: {o.outcome} ({clip(o.message, 200)})" for o in outcomes]
    return ("Deterministic checks (not conclusive on their own):\n" + "\n".join(notes) + "\n") if notes else ""


def _searched(calls: list[ToolCall]) -> str:
    return "\n".join(f"- {c.tool} {json.dumps(c.args)} -> {c.summary}" for c in calls[-12:]) or "(none)"


def _to_citations(reply: _Reply, ledger: EvidenceLedger) -> list[Citation]:
    out = []
    for cite in reply.citations[:6]:
        item = ledger.get(cite.evidence_id)
        if item is None:  # a citation must point at evidence the judge was shown
            continue
        end = cite.end_line if cite.end_line >= cite.start_line else cite.start_line
        out.append(Citation(file=item.file, start_line=cite.start_line, end_line=end, quote=cite.quote))
    return out


def heuristic_verdict(
    ctx: AgentContext, req: Requirement, plan: RulePlan, evidence: list[EvidenceItem], searched: list[ToolCall]
) -> Verdict:
    """Keyword baseline used without an LLM: the `offline` patterns of the natural-language rules of the plan."""
    rules = [ctx.catalog.get(r) for r in plan.rule_ids]
    rules = [r for r in rules if r is not None and r.type == "llm" and r.offline]
    if not rules:
        return Verdict(
            status="insufficient_evidence", method="heuristic", review_required=True,
            rationale="No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.",
        )

    def scan(patterns: list[str]) -> Citation | None:
        for item in evidence:
            for offset, line in enumerate(item.text.splitlines()):
                if any(re.search(p, line, re.I) for p in patterns):
                    number = item.start_line + offset
                    return Citation(file=item.file, start_line=number, end_line=number, quote=line.strip())
        return None

    for rule in rules:
        hit = scan(rule.offline.get("fail_patterns", []))
        if hit:
            return Verdict(status="non_compliant", method="heuristic", citations=[hit], confidence=0.5,
                           rationale=f"Keyword baseline: a violation pattern of {rule.id} matched.")
    for rule in rules:
        hit = scan(rule.offline.get("pass_patterns", []))
        if hit:
            return Verdict(status="compliant", method="heuristic", citations=[hit], confidence=0.5,
                           rationale=f"Keyword baseline: a compliance pattern of {rule.id} matched.")
    default = rules[0].offline.get("default") or rules[0].on_fail
    if default == "compliant":
        anchor = next((i for i in evidence if i.tool == "profile"), None) or next(
            (i for i in evidence if i.tool == "search_docs"), evidence[0] if evidence else None
        )
        if anchor is None:
            return Verdict(status="insufficient_evidence", method="heuristic", review_required=True,
                           rationale="Keyword baseline: nothing to cite.")
        line = next((n for n, text in enumerate(anchor.text.splitlines()) if text.strip()), 0)
        quote = anchor.text.splitlines()[line].strip()
        return Verdict(status="compliant", method="heuristic", confidence=0.4,
                       citations=[Citation(file=anchor.file, start_line=anchor.start_line + line,
                                           end_line=anchor.start_line + line, quote=quote)],
                       rationale=f"Keyword baseline: no violation pattern of {rules[0].id} found in the evidence.")
    if default == "insufficient_evidence":
        return Verdict(status="insufficient_evidence", method="heuristic", review_required=True,
                       rationale=f"Keyword baseline: no pattern of {rules[0].id} matched.")
    return Verdict(status="gap", method="heuristic", confidence=0.4,
                   rationale=f"Keyword baseline: no evidence of {rules[0].title.lower()} found after {len(searched)} searches.")


def judge(
    ctx: AgentContext,
    req: Requirement,
    plan: RulePlan,
    evidence: list[EvidenceItem],
    searched: list[ToolCall],
    ledger: EvidenceLedger,
    *,
    outcomes: list[RuleOutcome] | None = None,
    feedback: str = "",
) -> Verdict:
    if ctx.llm is None:
        return heuristic_verdict(ctx, req, plan, evidence, searched)
    blocks = "\n\n".join(render_item(item, max_lines=SHOWN_LINES) for item in evidence) or "(no evidence found)"
    user = USER.format(
        id=req.id, source=req.source, text=req.text, quote=clip(req.source_quote, 600),
        criteria=clip(plan.criteria or req.text, 700), rule_notes=_rule_notes(outcomes or []),
        feedback=f"A previous verdict was rejected: {feedback}\n" if feedback else "", evidence=blocks,
        searched=_searched(searched),
    )
    reply = ctx.ask("judge", SYSTEM, user, _Reply, think=ctx.settings.think_judge,
                    max_tokens=1500 if ctx.settings.think_judge else 400)
    if reply is None:
        verdict = heuristic_verdict(ctx, req, plan, evidence, searched)
        return verdict.model_copy(update={"method": "fallback", "review_required": True})
    return Verdict(
        status=reply.status, citations=_to_citations(reply, ledger), rationale=clip(reply.rationale, 900),
        confidence=max(0.0, min(1.0, reply.confidence)), method="llm",
    )
