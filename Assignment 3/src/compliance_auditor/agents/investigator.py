"""Agent 4 — Evidence Investigator: a ReAct loop over repository tools for one requirement.

A deterministic seed search (ranked retrieval + grep for the planned search terms) always runs first, so
the investigation never depends on the model alone; the LLM then decides, one tool call at a time, where
to look next and which evidence matters.
"""

from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import BaseModel

from ..evidence.tools import TOOL_DESCRIPTIONS, EvidenceLedger, Toolbox
from ..models import EvidenceItem, Requirement, RulePlan, SystemProfile, ToolCall
from .common import AgentContext, clip

SYSTEM = (
    "You are the Evidence Investigator of an AI compliance audit team. You search a software repository for "
    "evidence about ONE requirement by calling tools, one call per turn. Look both for evidence that the "
    "requirement is met and for evidence that it is violated. Reply with one compact JSON object on a single line and nothing else."
)

USER = """Requirement {id}: {text}
What to look for: {criteria}
Suggested search terms: {terms}
Likely locations: {paths}
{feedback}
Tools:
{tools}

Evidence collected so far:
{evidence}

Searches done so far:
{searched}

Last observation:
{observation}

You have {steps_left} tool call(s) left. Choose the next tool call, or "finish" when the evidence is enough to
decide (or when more searching is pointless). When you finish, list the ids of the evidence that matters.

JSON format: {{"thought": "at most 12 words", "action": "grep|read_file|search_docs|list_files|parse_iac|finish", "pattern": "", "path": "", "query": "", "start": 1, "end": 0, "evidence_ids": []}}"""


class _Action(BaseModel):
    thought: str
    action: Literal["grep", "read_file", "search_docs", "list_files", "parse_iac", "finish"]
    pattern: str
    path: str
    query: str
    start: int
    end: int
    evidence_ids: list[str]


class Investigation(BaseModel):
    evidence: list[EvidenceItem]
    searched: list[ToolCall]
    llm_steps: int = 0
    finished_by_agent: bool = False


_TOOL_PRIORITY = {"profile": 0, "read_file": 1, "parse_iac": 2, "search_docs": 3, "grep": 4}


def _summary(items: list[EvidenceItem], limit: int = 14) -> str:
    if not items:
        return "(none yet)"
    lines = []
    for item in items[-limit:]:
        first = next((line.strip() for line in item.text.splitlines() if line.strip()), "")
        lines.append(f"[{item.id}] {item.file}:{item.start_line}-{item.end_line} ({item.tool}): {clip(first, 110)}")
    return "\n".join(lines)


def _searched(calls: list[ToolCall]) -> str:
    if not calls:
        return "(none)"
    return "\n".join(f"- {c.tool} {json.dumps(c.args)} -> {c.summary}" for c in calls[-10:])


def seed(toolbox: Toolbox, req: Requirement, plan: RulePlan) -> tuple[list[ToolCall], str]:
    calls, observations = [], []
    query = " ".join([req.title, req.text, " ".join(plan.search_terms)])
    observation, _, call = toolbox.run("search_docs", {"query": query})
    calls.append(call)
    observations.append(observation)
    terms = [t.strip() for t in (plan.search_terms or req.search_hints) if len(t.strip()) >= 3][:6]
    if terms:
        observation, _, call = toolbox.run("grep", {"pattern": "|".join(re.escape(t) for t in terms)})
        calls.append(call)
        observations.append(observation)
    return calls, "\n\n".join(observations)


def select_evidence(
    ledger: EvidenceLedger, chosen: list[str], *, max_items: int, max_chars: int, seeded: int, mentioned: list[str] | None = None
) -> list[EvidenceItem]:
    """Evidence for the judge: what the agent chose when finishing; otherwise what it pointed at while searching,
    what its own tool calls found, then the seed search ranked by relevance (BM25 chunks before grep hits)."""
    def resolve(refs: list[str]) -> list[EvidenceItem]:
        found = [ledger.get(ref) for ref in refs]
        return [item for item in found if item is not None]

    if chosen and resolve(chosen):
        ordered = resolve(chosen)
    else:
        everything = list(ledger.items.values())
        found_by_agent = everything[seeded:][::-1]
        seeds = sorted(everything[:seeded], key=lambda i: (_TOOL_PRIORITY.get(i.tool, 9), -(i.score or 0)))
        ordered = resolve(mentioned or []) + found_by_agent + seeds
    selected, seen, used = [], set(), 0
    for item in ordered:
        if item.id in seen:
            continue
        if selected and (len(selected) >= max_items or used + len(item.text) > max_chars):
            break
        seen.add(item.id)
        selected.append(item)
        used += len(item.text)
    return selected


def investigate(
    ctx: AgentContext,
    req: Requirement,
    plan: RulePlan,
    ledger: EvidenceLedger,
    *,
    feedback: str = "",
    profile: SystemProfile | None = None,
) -> Investigation:
    toolbox = Toolbox(ctx.ws, ctx.index, ctx.iac, ledger)
    if profile is not None and req.kind == "prohibition":
        # The classifier's grounded evidence about what the system does is relevant to every prohibition.
        for c in profile.citations:
            lines = ctx.ws.lines(c.file)
            start, end = max(1, c.start_line - 2), min(len(lines), c.end_line + 2)
            ledger.add(c.file, start, end, "\n".join(lines[start - 1:end]), "profile")
    searched, observation = seed(toolbox, req, plan)
    seeded = len(ledger.items)
    chosen: list[str] = []
    mentioned: list[str] = []
    steps, finished = 0, False
    if ctx.llm is not None:
        done_calls: set[str] = set()
        note = f"\nA previous verdict on this requirement was rejected: {feedback}\nSearch for better evidence.\n" if feedback else ""
        for step in range(ctx.settings.max_steps):
            user = USER.format(
                id=req.id, text=req.text, criteria=clip(plan.criteria or req.text, 700),
                terms=", ".join(plan.search_terms) or "-", paths=", ".join(plan.target_paths) or "-", feedback=note,
                tools=TOOL_DESCRIPTIONS, evidence=_summary(list(ledger.items.values())), searched=_searched(searched),
                observation=clip(observation, 2200) if observation else "(none)", steps_left=ctx.settings.max_steps - step,
            )
            action = ctx.ask("investigator", SYSTEM, user, _Action, max_tokens=180)
            if action is None:
                break
            steps += 1
            if action.action == "finish":
                chosen, finished = action.evidence_ids, True
                break
            # The ids the agent points at while still searching are its running notion of what matters.
            mentioned += [ref for ref in action.evidence_ids if ref not in mentioned]
            args = {"pattern": action.pattern, "path": action.path, "query": action.query, "start": action.start, "end": action.end}
            key = json.dumps([action.action, {k: v for k, v in args.items() if v not in ("", 0, 1)}], sort_keys=True)
            if key in done_calls:
                break  # repeating a call means the agent has run out of ideas
            done_calls.add(key)
            observation, _, call = toolbox.run(action.action, args)
            searched.append(call)
    evidence = select_evidence(
        ledger, chosen, max_items=ctx.settings.max_evidence, max_chars=ctx.settings.evidence_chars, seeded=seeded,
        mentioned=mentioned,
    )
    return Investigation(evidence=evidence, searched=searched, llm_steps=steps, finished_by_agent=finished)
