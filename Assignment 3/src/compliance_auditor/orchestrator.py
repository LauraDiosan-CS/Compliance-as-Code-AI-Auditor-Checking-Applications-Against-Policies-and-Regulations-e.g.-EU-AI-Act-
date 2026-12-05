"""Orchestrator: a LangGraph state graph that coordinates the six agents and the deterministic components.

    START -> analyse_policy -> classify_system -> scope --(next requirement)--> plan_checks
    plan_checks --(deterministic rules planned)--> run_rules --(conclusive)--> verify
               \\--(otherwise)--------------------> investigate -> judge -> verify
    verify   --(citations rejected, attempts left)--> investigate
             --(LLM verdict claims compliance/violation)--> critique --(not supported, attempts left)--> investigate
             --> record --(more requirements)--> plan_checks | END

The overall phases are fixed (reproducible, explainable audits); inside them the agents decide where to look,
which tools to use and how to interpret what they find. Rule results and citation checks are deterministic.
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from . import __version__
from .agents import AgentContext, analyse_policy, classify_system, critique, investigate, judge, plan_checks
from .agents.judge import judge_view
from .config import AuditSettings
from .evidence.iac import parse_iac
from .evidence.search import ChunkIndex
from .evidence.tools import EvidenceLedger
from .evidence.workspace import Workspace
from .llm import LLM
from .models import (
    FINDING_STATUSES, STATUSES, AuditReport, CitationStats, LLMUsage, PolicyDocument, Requirement, RequirementResult,
    SystemProfile, ToolCall, TraceEvent, Verdict,
)
from .policy import load_policy
from .rules import RuleCatalog, RuleEngine
from .verifier import verify_verdict

SCOPE_LABELS = {
    "high_risk": "high-risk AI systems",
    "interacts_with_humans": "systems that interact directly with people",
    "generates_synthetic_content": "systems that generate synthetic content",
    "processes_personal_data": "systems that process personal data",
    "automated_decisions": "systems that take solely automated decisions about people",
}


class AuditState(TypedDict, total=False):
    requirements: list[Requirement]
    profile: SystemProfile
    queue: list[int]
    results: dict[int, RequirementResult]
    current: dict
    halted: bool
    halt_reason: str


def _condition_holds(tag: str, profile: SystemProfile) -> bool:
    if tag == "high_risk":
        return profile.risk_tier == "high"
    return bool(profile.flags.get(tag))


def _merge_calls(old: list[ToolCall], new: list[ToolCall]) -> list[ToolCall]:
    seen = {(c.tool, repr(sorted(c.args.items()))) for c in old}
    merged = list(old)
    for call in new:
        key = (call.tool, repr(sorted(call.args.items())))
        if key not in seen:
            seen.add(key)
            merged.append(call)
    return merged


def _rejected(verdict: Verdict, reason: str) -> Verdict:
    return Verdict(
        status="insufficient_evidence", method=verdict.method, citations=verdict.citations, review_required=True,
        rationale=f"The verdict '{verdict.status}' was not accepted: {reason}. Judge's rationale: {verdict.rationale}",
    )


def build_graph(ctx: AgentContext, policy: PolicyDocument, trace: list[TraceEvent]):
    settings = ctx.settings
    ledgers: dict[int, EvidenceLedger] = {}

    def event(step: str, detail: str, started: float, calls_before: int) -> TraceEvent:
        return TraceEvent(step=step, detail=detail, llm_calls=ctx.llm_calls - calls_before,
                          seconds=round(time.perf_counter() - started, 2))

    def analyse(state: AuditState) -> dict:
        started, calls = time.perf_counter(), ctx.llm_calls
        requirements = analyse_policy(ctx, policy)
        detail = f"{len(policy.clauses)} clauses -> {len(requirements)} requirements"
        trace.append(event("policy_analyst", detail, started, calls))
        ctx.log(f"Policy Analyst: {detail}")
        return {"requirements": requirements, "results": {}}

    def classify(state: AuditState) -> dict:
        started, calls = time.perf_counter(), ctx.llm_calls
        profile = classify_system(ctx)
        detail = f"{profile.risk_tier} ({profile.risk_basis}) via {profile.method}"
        trace.append(event("risk_classifier", detail, started, calls))
        ctx.log(f"Risk Classifier: {detail}")
        return {"profile": profile}

    def scope(state: AuditState) -> dict:
        profile, requirements = state["profile"], state["requirements"]
        results = dict(state.get("results") or {})
        halted = profile.risk_tier == "prohibited" and any(r.kind == "prohibition" for r in requirements)
        reason = (
            f"The system was classified as a prohibited AI practice ({profile.risk_basis}). It may not be placed on the "
            "market or used, so only the prohibitions were assessed."
        ) if halted else ""
        flags = ", ".join(f"{k}={v}" for k, v in profile.flags.items())
        queue = []
        for i, req in enumerate(requirements):
            if halted and req.kind != "prohibition":
                results[i] = RequirementResult(requirement=req, verdict=Verdict(
                    status="not_assessed", method="halt", rationale=f"Audit halted: {reason}"))
                continue
            missing = [t for t in req.applies_to if not _condition_holds(t, profile)]
            if missing:
                labels = " and ".join(SCOPE_LABELS.get(t, t) for t in missing)
                results[i] = RequirementResult(requirement=req, verdict=Verdict(
                    status="not_applicable", method="applicability",
                    rationale=f"Applies only to {labels}; the system profile is: risk tier {profile.risk_tier}, {flags}."))
                continue
            queue.append(i)
        queue.sort(key=lambda i: (requirements[i].kind != "prohibition", i))
        ctx.log(f"Scope: {len(queue)} requirements to audit, {len(results)} decided by applicability" + (" (HALTED)" if halted else ""))
        return {"results": results, "queue": queue, "halted": halted, "halt_reason": reason}

    def next_requirement(state: AuditState) -> str:
        return "plan_checks" if state.get("queue") else END

    def plan(state: AuditState) -> dict:
        queue = list(state["queue"])
        idx = queue.pop(0)
        req = state["requirements"][idx]
        ledgers[idx] = EvidenceLedger()
        started, calls = time.perf_counter(), ctx.llm_calls
        rule_plan = plan_checks(ctx, req)
        done = len(state["results"]) + 1
        ctx.log(f"[{done}/{len(state['requirements'])}] {req.id}: {rule_plan.rule_ids or 'no catalog rule'} ({rule_plan.source})")
        current = {
            "idx": idx, "plan": rule_plan, "outcomes": [], "evidence": [], "searched": [], "verdict": None,
            "attempts": 0, "feedback": "", "critic_notes": [], "stats": CitationStats(), "route": "",
            "trace": [event("rule_mapper", f"rules {rule_plan.rule_ids} ({rule_plan.source})", started, calls)],
        }
        return {"queue": queue, "current": current}

    def after_plan(state: AuditState) -> str:
        rule_ids = state["current"]["plan"].rule_ids
        deterministic = [r for r in rule_ids if ctx.catalog.get(r) and ctx.catalog.get(r).type != "llm"]
        return "run_rules" if deterministic else "investigate"

    def run_rules(state: AuditState) -> dict:
        current = dict(state["current"])
        started, calls = time.perf_counter(), ctx.llm_calls
        rule_plan = current["plan"]
        outcomes = ctx.rules.run(rule_plan.rule_ids)
        verdict = RuleEngine.decide(outcomes)
        semantic = any(ctx.catalog.get(r) and ctx.catalog.get(r).type == "llm" for r in rule_plan.rule_ids)
        # With an LLM, only a deterministic violation is conclusive on its own. A structural check that passes or
        # finds nothing (e.g. "no file named docs/risk*.md") becomes context for the judge when a semantic rule is
        # planned or when the model itself chose the check: the evidence may simply be named differently.
        if (verdict is not None and ctx.llm is not None and verdict.status != "non_compliant"
                and (semantic or (verdict.status == "gap" and rule_plan.source == "llm"))):
            verdict = None
        current["outcomes"] = outcomes
        current["verdict"] = verdict
        detail = "; ".join(f"{o.rule_id}={o.outcome}" for o in outcomes) + ("" if verdict else " -> judge decides")
        current["trace"] = current["trace"] + [event("rule_engine", detail, started, calls)]
        return {"current": current}

    def after_rules(state: AuditState) -> str:
        return "verify" if state["current"]["verdict"] is not None else "investigate"

    def investigate_node(state: AuditState) -> dict:
        current = dict(state["current"])
        req = state["requirements"][current["idx"]]
        started, calls = time.perf_counter(), ctx.llm_calls
        found = investigate(ctx, req, current["plan"], ledgers[current["idx"]], feedback=current["feedback"],
                            profile=state["profile"])
        current["evidence"] = found.evidence
        current["searched"] = _merge_calls(current["searched"], found.searched)
        current["attempts"] += 1
        detail = (f"attempt {current['attempts']}: {len(found.searched)} tool calls "
                  f"({found.llm_steps} chosen by the agent), {len(found.evidence)} evidence items selected")
        current["trace"] = current["trace"] + [event("investigator", detail, started, calls)]
        return {"current": current}

    def judge_node(state: AuditState) -> dict:
        current = dict(state["current"])
        req = state["requirements"][current["idx"]]
        started, calls = time.perf_counter(), ctx.llm_calls
        verdict = judge(ctx, req, current["plan"], current["evidence"], current["searched"], ledgers[current["idx"]],
                        outcomes=current["outcomes"], feedback=current["feedback"])
        current["verdict"] = verdict
        current["trace"] = current["trace"] + [event("judge", f"{verdict.status} ({verdict.method})", started, calls)]
        return {"current": current}

    def verify_node(state: AuditState) -> dict:
        current = dict(state["current"])
        verdict: Verdict = current["verdict"]
        started = time.perf_counter()
        from_rules = verdict.method == "rule"
        shown = None if from_rules else current["evidence"]
        if verdict.method == "llm":  # the model can only have copied lines it was actually shown
            shown = judge_view(current["evidence"])
        checked, problems = verify_verdict(
            ctx.ws, verdict, shown=shown, searched=current["searched"],
            rule_outcomes=current["outcomes"] if from_rules else None,
            stats=current["stats"] if verdict.method == "llm" else None,
        )
        if problems and from_rules:
            checked = checked.model_copy(update={"review_required": True})
            problems = []
        if problems and verdict.method == "llm" and current["attempts"] < settings.max_attempts:
            current["route"], current["feedback"] = "investigate", "; ".join(problems)
        elif problems:
            current["route"], checked = "record", _rejected(checked, "; ".join(problems))
        elif (settings.critic and ctx.llm is not None and checked.method == "llm"
              and checked.status in (("compliant", "non_compliant") if settings.critic_all else ("compliant",))):
            current["route"] = "critique"
        else:
            current["route"] = "record"
        current["verdict"] = checked
        detail = "accepted" if not problems else "rejected: " + "; ".join(problems)
        current["trace"] = current["trace"] + [event("citation_verifier", detail, started, ctx.llm_calls)]
        return {"current": current}

    def critique_node(state: AuditState) -> dict:
        current = dict(state["current"])
        req = state["requirements"][current["idx"]]
        verdict: Verdict = current["verdict"]
        started, calls = time.perf_counter(), ctx.llm_calls
        review = critique(ctx, req, verdict)
        if review is None or review.is_supported:
            current["route"] = "record"
            detail = "supported" if review else "no reply (verdict kept)"
        else:
            current["critic_notes"] = current["critic_notes"] + [review.objection]
            if current["attempts"] < settings.max_attempts:
                current["route"] = "investigate"
                current["feedback"] = f"the Critic found that the cited evidence does not support '{verdict.status}': {review.objection}"
            else:
                current["route"] = "record"
                current["verdict"] = _rejected(verdict, f"the Critic found it unsupported ({review.objection})")
            detail = f"not supported: {review.objection}"
        current["trace"] = current["trace"] + [event("critic", detail, started, calls)]
        return {"current": current}

    def record(state: AuditState) -> dict:
        current = state["current"]
        idx = current["idx"]
        result = RequirementResult(
            requirement=state["requirements"][idx], plan=current["plan"], rule_outcomes=current["outcomes"],
            evidence=current["evidence"], searched=current["searched"], verdict=current["verdict"],
            attempts=current["attempts"], critic_notes=current["critic_notes"], citation_stats=current["stats"],
            trace=current["trace"],
        )
        results = dict(state["results"])
        results[idx] = result
        ctx.log(f"    -> {result.verdict.status} ({result.verdict.method})")
        return {"results": results, "current": {}}

    graph = StateGraph(AuditState)
    for name, node in [
        ("analyse_policy", analyse), ("classify_system", classify), ("scope", scope), ("plan_checks", plan),
        ("run_rules", run_rules), ("investigate", investigate_node), ("judge", judge_node), ("verify", verify_node),
        ("critique", critique_node), ("record", record),
    ]:
        graph.add_node(name, node)
    graph.add_edge(START, "analyse_policy")
    graph.add_edge("analyse_policy", "classify_system")
    graph.add_edge("classify_system", "scope")
    graph.add_conditional_edges("scope", next_requirement, ["plan_checks", END])
    graph.add_conditional_edges("plan_checks", after_plan, ["run_rules", "investigate"])
    graph.add_conditional_edges("run_rules", after_rules, ["verify", "investigate"])
    graph.add_edge("investigate", "judge")
    graph.add_edge("judge", "verify")
    graph.add_conditional_edges("verify", lambda s: s["current"]["route"], ["investigate", "critique", "record"])
    graph.add_conditional_edges("critique", lambda s: s["current"]["route"], ["investigate", "record"])
    graph.add_conditional_edges("record", next_requirement, ["plan_checks", END])
    return graph.compile()


class Auditor:
    """Policy + application in, AuditReport out."""

    def __init__(
        self,
        policy_path: str | Path,
        app_path: str | Path,
        *,
        llm: LLM | None = None,
        settings: AuditSettings | None = None,
        rules_dirs: list[str | Path] | None = None,
        opa_path: str | None = None,
        log: Callable[[str], None] | None = None,
    ):
        self.policy_path, self.app_path = Path(policy_path), Path(app_path)
        self.llm = llm
        self.settings = settings or AuditSettings()
        self.rules_dirs = rules_dirs
        self.opa_path = opa_path
        self.log = log or (lambda message: None)

    def run(self) -> AuditReport:
        started = time.perf_counter()
        policy = load_policy(self.policy_path)
        ws = Workspace(self.app_path)
        iac = parse_iac(ws)
        catalog = RuleCatalog.load(self.rules_dirs)
        engine = RuleEngine(catalog, ws, iac, self.opa_path)
        if self.llm is not None:
            self.llm.usage = LLMUsage(backend=self.llm.backend.name, model=self.llm.backend.model)
        ctx = AgentContext(ws=ws, index=ChunkIndex(ws), iac=iac, catalog=catalog, rules=engine,
                           settings=self.settings, llm=self.llm, log=self.log)
        trace: list[TraceEvent] = []
        graph = build_graph(ctx, policy, trace)
        limit = 100 + 40 * max(1, len(policy.clauses)) * 3
        final = graph.invoke({}, config={"recursion_limit": limit})
        results = [final["results"][i] for i in sorted(final["results"])]
        summary = {status: sum(r.verdict.status == status for r in results) for status in STATUSES}
        summary["requirements"] = len(results)
        summary["findings"] = sum(r.verdict.status in FINDING_STATUSES for r in results)
        summary["review_required"] = sum(
            r.verdict.review_required or r.verdict.status == "insufficient_evidence" for r in results
        )
        inventory = ws.inventory()
        warnings = list(iac.errors)
        if engine.rego.error:
            warnings.append(engine.rego.error)
        return AuditReport(
            audit_id=uuid.uuid4().hex[:12],
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            tool_version=__version__,
            policy={"name": policy.name, "title": policy.title, "path": policy.path, "sha256": policy.sha256,
                    "format": policy.format, "clauses": len(policy.clauses)},
            app={"name": inventory.name, "root": inventory.root, "files": len(inventory.files),
                 "by_kind": {k: len(v) for k, v in inventory.by_kind.items()}, "fingerprint": inventory.fingerprint},
            profile=final["profile"], halted=bool(final.get("halted")), halt_reason=final.get("halt_reason", ""),
            results=results, summary=summary,
            usage=self.llm.usage.model_copy(deep=True) if self.llm else LLMUsage(),
            settings={**self.settings.as_dict(), "rules_loaded": len(catalog), "opa": engine.rego.opa},
            seconds=round(time.perf_counter() - started, 2), trace=trace, warnings=warnings,
        )
