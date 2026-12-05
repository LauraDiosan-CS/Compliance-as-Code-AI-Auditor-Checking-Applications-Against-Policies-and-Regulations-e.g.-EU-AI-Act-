"""Agent 3 — Rule Mapper: chooses catalog rules for a requirement and plans the evidence search."""

from __future__ import annotations

from pydantic import BaseModel

from ..models import Requirement, RulePlan
from .common import AgentContext, clip

SYSTEM = (
    "You are the Rule Mapper of an AI compliance audit team. For one requirement you choose, from a catalog of "
    "available checks, the ones that verify it, and you plan the evidence search for whatever the checks do not "
    "cover. Reply with one compact JSON object on a single line and nothing else."
)

USER = """Requirement {id} ({source}): {text}

Available checks:
{candidates}

Repository directories and top-level files: {dirs}

Choose 0-3 check ids from the list above:
- rego and yaml checks are deterministic: choose them only if their result fully decides the requirement;
- llm checks are judged by a model on collected evidence: choose one when interpretation is needed;
- choose none if nothing fits.
Also write:
- criteria: what evidence would show that the requirement is met or violated (one sentence)
- search_terms: 3-8 words or identifiers to search for in the repository
- target_paths: 1-4 directories or files from the list above where the evidence probably is
- rationale: at most 12 words

JSON format: {{"rule_ids": ["..."], "criteria": "...", "search_terms": ["..."], "target_paths": ["..."], "rationale": "..."}}"""


class _Reply(BaseModel):
    rule_ids: list[str]
    criteria: str
    search_terms: list[str]
    target_paths: list[str]
    rationale: str


def _criteria(ctx: AgentContext, rule_ids: list[str], fallback: str) -> str:
    texts = [ctx.catalog.get(r).criteria for r in rule_ids if ctx.catalog.get(r) and ctx.catalog.get(r).criteria]
    return " ".join(texts) or fallback


def _terms(ctx: AgentContext, rule_ids: list[str], req: Requirement) -> list[str]:
    terms: list[str] = []
    for rule_id in rule_ids:
        rule = ctx.catalog.get(rule_id)
        terms += rule.search_terms if rule else []
    terms += req.search_hints
    return list(dict.fromkeys(t for t in terms if t.strip()))[:8]


def _paths(ctx: AgentContext, rule_ids: list[str]) -> list[str]:
    paths: list[str] = []
    for rule_id in rule_ids:
        rule = ctx.catalog.get(rule_id)
        paths += rule.target_paths if rule else []
    return _valid_paths(ctx, paths)


def _valid_paths(ctx: AgentContext, paths: list[str]) -> list[str]:
    valid = []
    for path in paths:
        path = path.strip().replace("\\", "/")
        while path.startswith("./"):
            path = path[2:]
        path = path.lstrip("/")
        if path and ctx.ws.match([path]) and path not in valid:
            valid.append(path)
    return valid[:4]


def heuristic_plan(ctx: AgentContext, req: Requirement) -> RulePlan:
    matches = ctx.catalog.heuristic_matches(f"{req.title}. {req.text} {req.source_quote}")
    # Deterministic checks first, at most three rules in total.
    ordered = [r.id for r in matches if r.type != "llm"][:2] + [r.id for r in matches if r.type == "llm"][:1]
    return RulePlan(
        rule_ids=ordered, criteria=_criteria(ctx, ordered, req.text), search_terms=_terms(ctx, ordered, req),
        target_paths=_paths(ctx, ordered), rationale="applies_when patterns of the rule catalog", source="heuristic",
    )


def plan_checks(ctx: AgentContext, req: Requirement) -> RulePlan:
    if req.rule_ids:
        known = [r for r in req.rule_ids if ctx.catalog.get(r)]
        return RulePlan(
            rule_ids=known, criteria=_criteria(ctx, known, req.text), search_terms=_terms(ctx, known, req),
            target_paths=_paths(ctx, known), rationale="rules named by the policy itself", source="explicit",
        )
    if ctx.llm is None:
        return heuristic_plan(ctx, req)
    # The verbatim clause is part of the query: a model's paraphrase can drop the terms that identify a rule.
    candidates = ctx.catalog.candidates(f"{req.title}. {req.text} {req.source_quote} {' '.join(req.search_hints)}", k=8)
    listing = "\n".join(rule.catalog_line() for rule, _ in candidates)
    top_level = sorted({f.split("/", 1)[0] + ("/" if "/" in f else "") for f in ctx.ws.files})
    dirs = ", ".join(sorted(set(ctx.ws.directories()[:30]) | set(top_level)))
    user = USER.format(id=req.id, source=req.source, text=req.text, candidates=listing or "(none)", dirs=dirs)
    reply = ctx.ask("rule_mapper", SYSTEM, user, _Reply, max_tokens=250)
    if reply is None:
        return heuristic_plan(ctx, req)
    allowed = {rule.id for rule, _ in candidates}
    chosen = list(dict.fromkeys(r for r in reply.rule_ids if r in allowed))[:3]
    search_terms = [t for t in reply.search_terms if t.strip()][:8] or _terms(ctx, chosen, req)
    rule_criteria = _criteria(ctx, chosen, "")
    criteria = " ".join(part for part in (rule_criteria, clip(reply.criteria, 500)) if part) or req.text
    return RulePlan(
        rule_ids=chosen, criteria=criteria, search_terms=search_terms,
        target_paths=_valid_paths(ctx, reply.target_paths) or _paths(ctx, chosen),
        rationale=clip(reply.rationale, 300), source="llm",
    )
