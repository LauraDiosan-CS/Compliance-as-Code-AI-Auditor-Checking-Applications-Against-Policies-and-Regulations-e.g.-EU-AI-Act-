"""Markdown audit report: traceability matrix, findings with cited lines, review queue and audit trail."""

from __future__ import annotations

import json

from ..models import AuditReport, RequirementResult

LABELS = {
    "compliant": "✅ compliant",
    "non_compliant": "❌ non-compliant",
    "gap": "⚠️ gap",
    "insufficient_evidence": "❔ insufficient evidence",
    "not_applicable": "➖ not applicable",
    "not_assessed": "⏸ not assessed",
}
ORDER = ["non_compliant", "gap", "insufficient_evidence", "compliant", "not_applicable", "not_assessed"]


def cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def method_of(result: RequirementResult) -> str:
    verdict = result.verdict
    rules = result.plan.rule_ids if result.plan else []
    if verdict.method == "rule":
        deciding = [o.rule_id for o in result.rule_outcomes if o.outcome in ("pass", "fail")]
        return "rule: " + ", ".join(deciding or rules)
    if verdict.method == "llm":
        return "LLM judge" + (f" ({', '.join(r for r in rules if r.startswith('nl.'))})" if any(r.startswith("nl.") for r in rules) else "")
    return {"heuristic": "keyword baseline", "fallback": "keyword baseline (LLM failed)",
            "applicability": "applicability", "halt": "audit halted"}.get(verdict.method, verdict.method)


def evidence_of(result: RequirementResult, limit: int = 3) -> str:
    verdict = result.verdict
    if verdict.citations:
        refs = [f"`{c.file}:{c.start_line}`" if c.start_line == c.end_line else f"`{c.file}:{c.start_line}-{c.end_line}`"
                for c in verdict.citations[:limit]]
        more = f" +{len(verdict.citations) - limit}" if len(verdict.citations) > limit else ""
        return ", ".join(refs) + more
    if verdict.status == "gap":
        return f"missing (searched: {len(result.searched)} tool calls)" if result.searched else "missing"
    if verdict.status in ("not_applicable", "not_assessed"):
        return "—"
    return "no verifiable evidence"


def _citation_blocks(result: RequirementResult) -> list[str]:
    lines = []
    for c in result.verdict.citations[:6]:
        location = f"{c.file}:{c.start_line}" + (f"-{c.end_line}" if c.end_line != c.start_line else "")
        note = f" _({c.note})_" if c.note else ""
        lines.append(f"- `{location}`{note}")
        lines.append("  ```")
        lines.extend(f"  {q}" for q in c.quote.splitlines()[:6])
        lines.append("  ```")
    return lines


def _searched(result: RequirementResult, limit: int = 8) -> list[str]:
    return [f"  - `{c.tool}` {cell(json.dumps(c.args))} → {cell(c.summary)}" for c in result.searched[:limit]]


def _detail(result: RequirementResult) -> list[str]:
    req, verdict = result.requirement, result.verdict
    out = [f"### {LABELS[verdict.status]} — {req.id}: {cell(req.title)}", ""]
    out.append(f"**Requirement:** {req.text}  ")
    out.append(f"**Source:** {req.source}  ")
    out.append(f"**Checked by:** {method_of(result)}" + (f", confidence {verdict.confidence:.2f}" if verdict.confidence is not None else "") + "  ")
    if verdict.review_required:
        out.append("**Human review required.**  ")
    out += ["", f"> {cell(req.source_quote)}", "", f"**Rationale:** {verdict.rationale}", ""]
    if verdict.citations:
        out += ["**Evidence:**", *_citation_blocks(result), ""]
    if result.rule_outcomes:
        out.append("**Deterministic checks:**")
        out += [f"- `{o.rule_id}` ({o.engine}): {o.outcome} — {cell(o.message)}" for o in result.rule_outcomes]
        out.append("")
    if result.searched and verdict.status in ("gap", "insufficient_evidence", "non_compliant", "compliant"):
        out += ["<details><summary>Searches performed</summary>", "", *_searched(result), "", "</details>", ""]
    if result.critic_notes:
        out += ["**Critic:** " + " / ".join(cell(n) for n in result.critic_notes), ""]
    return out


def to_markdown(report: AuditReport) -> str:
    s, p = report.summary, report.profile
    llm = f"{report.usage.backend}:{report.usage.model}" if report.usage.backend != "none" else "none (deterministic baseline)"
    out = [
        f"# Compliance audit — {report.policy['title']}",
        "",
        f"**Application:** `{report.app['name']}` ({report.app['files']} files) · **Policy:** `{report.policy['name']}` "
        f"({report.policy['clauses']} clauses) · **Audit:** `{report.audit_id}` · **Date:** {report.created_at} · "
        f"**Auditor:** compliance-auditor {report.tool_version} · **LLM:** {llm}",
        "",
        f"> **{s['findings']} finding(s)**: {s['non_compliant']} non-compliant, {s['gap']} gap(s); "
        f"{s['compliant']} compliant; {s['review_required']} need human review; "
        f"{s['not_applicable']} not applicable" + (f"; {s['not_assessed']} not assessed" if s["not_assessed"] else "") + ".",
        "",
    ]
    if report.halted:
        out += [f"> ⛔ **Audit halted.** {report.halt_reason}", ""]
    out += [
        "## System profile",
        "",
        "| Risk tier | Basis | Interacts with people | Generates content | Personal data | Automated decisions | Determined by |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        f"| **{p.risk_tier}** | {cell(p.risk_basis)} | {p.flags.get('interacts_with_humans')} | "
        f"{p.flags.get('generates_synthetic_content')} | {p.flags.get('processes_personal_data')} | "
        f"{p.flags.get('automated_decisions')} | {p.method} |",
        "",
        f"{p.rationale}",
        "",
    ]
    if p.review_required:
        out += ["> ⚠️ **The risk classification needs human confirmation** (see the rationale above).", ""]
    if p.citations:
        out += ["Evidence:"] + [f"- `{c.file}:{c.start_line}` — {cell(c.quote)}" for c in p.citations] + [""]
    out += ["## Summary", "", "| Status | Requirements |", "| --- | --- |"]
    out += [f"| {LABELS[status]} | {s[status]} |" for status in ORDER]
    out += ["", "## Traceability matrix", "", "| Requirement | Title | Status | Evidence or gap | Checked by |",
            "| --- | --- | --- | --- | --- |"]
    for r in report.results:
        out.append(f"| {cell(r.requirement.id)} | {cell(r.requirement.title)} | {LABELS[r.verdict.status]} | "
                   f"{evidence_of(r)} | {cell(method_of(r))} |")
    findings = [r for r in report.results if r.verdict.status in ("non_compliant", "gap")]
    passed = [r for r in report.results if r.verdict.status == "compliant"]
    review = [r for r in report.results if r.verdict.status == "insufficient_evidence" or r.verdict.review_required]
    scoped = [r for r in report.results if r.verdict.status in ("not_applicable", "not_assessed")]
    out += ["", f"## Findings ({len(findings)})", ""]
    for r in sorted(findings, key=lambda r: ORDER.index(r.verdict.status)):
        out += _detail(r)
    if review:
        out += [f"## Human review queue ({len(review)})", ""]
        for r in review:
            if r.verdict.status == "insufficient_evidence":
                out += _detail(r)
            else:
                out += [f"- {r.requirement.id} ({LABELS[r.verdict.status]}): flagged for review", ""]
    out += [f"## Compliant requirements ({len(passed)})", ""]
    for r in passed:
        out += _detail(r)
    if scoped:
        out += [f"## Not applicable / not assessed ({len(scoped)})", "", "| Requirement | Status | Reason |", "| --- | --- | --- |"]
        out += [f"| {cell(r.requirement.id)} | {LABELS[r.verdict.status]} | {cell(r.verdict.rationale)} |" for r in scoped]
        out.append("")
    u = report.usage
    out += [
        "## Audit trail",
        "",
        f"- Policy file `{report.policy['path']}` sha256 `{report.policy['sha256'][:16]}…`; application fingerprint "
        f"`{report.app['fingerprint'][:16]}…` (sha256 over all files).",
        f"- Settings: {cell(json.dumps({k: v for k, v in report.settings.items() if k != 'opa'}))}",
        f"- LLM usage: {u.calls} calls ({u.failed_calls} failed, {u.invalid_replies} invalid replies), "
        f"{u.prompt_tokens} prompt + {u.completion_tokens} completion tokens, {u.seconds:.0f}s; per agent: "
        f"{cell(json.dumps(u.calls_by_agent))}; deterministic fallbacks: {cell(json.dumps(u.fallbacks_by_agent))}.",
        f"- Total audit time: {report.seconds:.1f}s.",
    ]
    if report.warnings:
        out += ["- Warnings: " + "; ".join(cell(w) for w in report.warnings)]
    out += ["", "<details><summary>Per-requirement agent trace</summary>", ""]
    for r in report.results:
        if r.trace:
            steps = " → ".join(f"{t.step} ({cell(t.detail)}{', ' + str(t.llm_calls) + ' LLM calls' if t.llm_calls else ''})" for t in r.trace)
            out.append(f"- **{cell(r.requirement.id)}**: {steps}")
    out += ["", "</details>", ""]
    return "\n".join(out)
