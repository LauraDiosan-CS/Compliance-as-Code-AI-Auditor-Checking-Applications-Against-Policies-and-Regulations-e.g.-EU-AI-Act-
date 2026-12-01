"""Agent 1 — Policy Analyst: policy clauses -> atomic, verifiable requirements."""

from __future__ import annotations

import re

from pydantic import BaseModel

from ..models import SCOPE_TAGS, PolicyClause, PolicyDocument, Requirement
from .common import AgentContext, clip, infer_kind, infer_scope, keywords

SYSTEM = (
    "You are the Policy Analyst of an AI compliance audit team. You turn policy clauses into atomic, verifiable "
    "requirements that an auditor can check against an application's source code, configuration, "
    "infrastructure-as-code and documentation. Reply with one compact JSON object on a single line and nothing else."
)

USER = """Policy: {title}

Clauses:
{clauses}

For EVERY clause return one requirement (two or three only if the clause contains clearly separate obligations).
- clause_id: copy the clause id exactly as written above
- title: 3-8 words
- text: one testable sentence about the audited system: what must be true in its code, configuration or documentation
- search_hints: 3-6 concrete words or identifiers likely to appear in code, configuration or documentation

JSON format: {{"requirements": [{{"clause_id": "...", "title": "...", "text": "...", "search_hints": ["..."]}}]}}"""


# Every field is required: with constrained decoding, optional fields are simply skipped by small models.
# Applicability and kind are NOT asked: they come from explicit scope phrases in the clause (see
# infer_scope / infer_kind), because skipping a requirement must never rest on a model's guess.
class _Derived(BaseModel):
    clause_id: str
    title: str
    text: str
    search_hints: list[str]


class _Reply(BaseModel):
    requirements: list[_Derived]


def _norm_id(clause_id: str) -> str:
    return re.sub(r"[\s.\[\]]", "", clause_id.lower().replace("article", "art"))


def _title(clause: PolicyClause) -> str:
    heading = re.sub(r"^Article \d+[a-z]?\s*—\s*", "", clause.heading).strip()
    return heading or clip(clause.text, 60)


def heuristic_requirement(policy: PolicyDocument, clause: PolicyClause) -> Requirement:
    return Requirement(
        id=clause.clause_id, clause_id=clause.clause_id, title=_title(clause), text=clip(clause.text, 400),
        source=f"{policy.title}, {clause.clause_id}", source_quote=clause.text, kind=infer_kind(clause.text),
        applies_to=infer_scope(clause.text), search_hints=keywords(clause.text), derived_by="heuristic",
    )


def _structured(policy: PolicyDocument) -> list[Requirement]:
    quotes = {c.clause_id: c.text for c in policy.clauses}
    out = []
    for item in policy.structured_requirements or []:
        text = item["text"]
        out.append(Requirement(
            id=item["clause_id"], clause_id=item["clause_id"], title=item["title"], text=text,
            source=f"{policy.title}, {item['clause_id']}", source_quote=quotes.get(item["clause_id"], text),
            kind=item.get("kind", "obligation"),
            applies_to=[t for t in item.get("applies_to", []) if t in SCOPE_TAGS] or infer_scope(text),
            rule_ids=item.get("rule_ids", []), search_hints=item.get("search_hints") or keywords(text),
            derived_by="structured",
        ))
    return out


def analyse_policy(ctx: AgentContext, policy: PolicyDocument) -> list[Requirement]:
    if policy.structured_requirements is not None:
        return _structured(policy)
    requirements: list[Requirement] = []
    batch_size = max(1, ctx.settings.analyst_batch)
    for start in range(0, len(policy.clauses), batch_size):
        batch = policy.clauses[start:start + batch_size]
        listing = "\n".join(f"[{c.clause_id}] {clip(c.text, 900)}" for c in batch)
        reply = ctx.ask("policy_analyst", SYSTEM, USER.format(title=policy.title, clauses=listing), _Reply,
                        max_tokens=160 + 130 * len(batch))
        by_clause: dict[str, list[_Derived]] = {}
        if reply is not None:
            ids = {_norm_id(c.clause_id): c.clause_id for c in batch}
            for derived in reply.requirements:
                clause_id = ids.get(_norm_id(derived.clause_id))
                if not clause_id or not derived.text.strip():
                    continue
                known = {d.text.strip().lower() for d in by_clause.get(clause_id, [])}
                if derived.text.strip().lower() not in known:  # small models sometimes repeat items
                    by_clause.setdefault(clause_id, []).append(derived)
        for clause in batch:
            derived_list = by_clause.get(clause.clause_id, [])[:3]
            if not derived_list:
                requirements.append(heuristic_requirement(policy, clause))
                continue
            for n, derived in enumerate(derived_list, 1):
                requirements.append(Requirement(
                    id=clause.clause_id if len(derived_list) == 1 else f"{clause.clause_id}#{n}",
                    clause_id=clause.clause_id, title=clip(derived.title, 80) or _title(clause),
                    text=clip(derived.text, 400), source=f"{policy.title}, {clause.clause_id}",
                    source_quote=clause.text, kind=infer_kind(clause.text), applies_to=infer_scope(clause.text),
                    search_hints=[h for h in derived.search_hints if h.strip()][:6] or keywords(clause.text),
                    derived_by="llm",
                ))
    return requirements
