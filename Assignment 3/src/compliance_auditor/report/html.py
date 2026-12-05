"""Self-contained HTML audit report (no external assets)."""

from __future__ import annotations

import html
import json

from ..models import AuditReport, RequirementResult
from .markdown import LABELS, ORDER, evidence_of, method_of

COLORS = {
    "compliant": "#1a7f37", "non_compliant": "#cf222e", "gap": "#bf8700", "insufficient_evidence": "#6e40c9",
    "not_applicable": "#6e7781", "not_assessed": "#6e7781",
}
CSS = """
body{font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:1180px;margin:2rem auto;padding:0 1rem;color:#1f2328}
h1{font-size:1.6rem;margin-bottom:.2rem} h2{margin-top:2rem;border-bottom:1px solid #d0d7de;padding-bottom:.3rem}
table{border-collapse:collapse;width:100%;margin:.5rem 0 1rem} th,td{border:1px solid #d0d7de;padding:.35rem .5rem;text-align:left;vertical-align:top}
th{background:#f6f8fa} code,pre{font-family:ui-monospace,Consolas,monospace;font-size:.85em} pre{background:#f6f8fa;padding:.5rem;overflow:auto;margin:.2rem 0}
.badge{display:inline-block;padding:.05rem .5rem;border-radius:1rem;color:#fff;font-size:.8rem;white-space:nowrap}
.meta{color:#57606a} .halt{background:#ffebe9;border:1px solid #cf222e;padding:.6rem;border-radius:.4rem}
.cards{display:flex;gap:.6rem;flex-wrap:wrap} .card{border:1px solid #d0d7de;border-radius:.5rem;padding:.4rem .8rem;min-width:7rem}
.card b{font-size:1.4rem;display:block} details.req{border:1px solid #d0d7de;border-radius:.4rem;margin:.4rem 0;padding:.3rem .6rem}
details.req summary{cursor:pointer} blockquote{margin:.4rem 0;padding-left:.8rem;border-left:3px solid #d0d7de;color:#57606a}
"""


def _e(text) -> str:
    return html.escape(str(text))


def _badge(status: str) -> str:
    return f'<span class="badge" style="background:{COLORS[status]}">{_e(LABELS[status].split(" ", 1)[1])}</span>'


def _requirement(r: RequirementResult) -> str:
    req, v = r.requirement, r.verdict
    parts = [
        f'<details class="req"><summary>{_badge(v.status)} <b>{_e(req.id)}</b> {_e(req.title)} '
        f'<span class="meta">— {_e(method_of(r))}{" · review required" if v.review_required else ""}</span></summary>',
        f"<p><b>Requirement:</b> {_e(req.text)}<br><b>Source:</b> {_e(req.source)}</p>",
        f"<blockquote>{_e(req.source_quote)}</blockquote>",
        f"<p><b>Rationale:</b> {_e(v.rationale)}</p>",
    ]
    for c in v.citations[:6]:
        location = f"{c.file}:{c.start_line}" + (f"-{c.end_line}" if c.end_line != c.start_line else "")
        note = f' <span class="meta">({_e(c.note)})</span>' if c.note else ""
        parts.append(f"<p><code>{_e(location)}</code>{note}</p><pre>{_e(c.quote)}</pre>")
    if r.rule_outcomes:
        rows = "".join(f"<tr><td><code>{_e(o.rule_id)}</code></td><td>{_e(o.engine)}</td><td>{_e(o.outcome)}</td><td>{_e(o.message)}</td></tr>"
                       for o in r.rule_outcomes)
        parts.append(f"<table><tr><th>Rule</th><th>Engine</th><th>Outcome</th><th>Message</th></tr>{rows}</table>")
    if r.searched:
        items = "".join(f"<li><code>{_e(c.tool)}</code> {_e(json.dumps(c.args))} → {_e(c.summary)}</li>" for c in r.searched[:10])
        parts.append(f"<p><b>Searches:</b></p><ul>{items}</ul>")
    if r.critic_notes:
        parts.append(f"<p><b>Critic:</b> {_e(' / '.join(r.critic_notes))}</p>")
    if r.trace:
        steps = " → ".join(f"{_e(t.step)} ({_e(t.detail)})" for t in r.trace)
        parts.append(f'<p class="meta"><b>Trace:</b> {steps}</p>')
    parts.append("</details>")
    return "\n".join(parts)


def to_html(report: AuditReport) -> str:
    s, p = report.summary, report.profile
    llm = f"{report.usage.backend}:{report.usage.model}" if report.usage.backend != "none" else "none (deterministic baseline)"
    cards = "".join(f'<div class="card" style="border-color:{COLORS[st]}"><b>{s[st]}</b>{_e(LABELS[st].split(" ", 1)[1])}</div>' for st in ORDER)
    rows = "".join(
        f"<tr><td><b>{_e(r.requirement.id)}</b></td><td>{_e(r.requirement.title)}</td><td>{_badge(r.verdict.status)}</td>"
        f"<td>{_e(evidence_of(r).replace('`', ''))}</td><td>{_e(method_of(r))}</td></tr>" for r in report.results
    )
    profile_cites = "".join(f"<li><code>{_e(c.file)}:{c.start_line}</code> — {_e(c.quote)}</li>" for c in p.citations)
    halt = f'<p class="halt">⛔ <b>Audit halted.</b> {_e(report.halt_reason)}</p>' if report.halted else ""
    review = '<p class="halt">⚠️ <b>The risk classification needs human confirmation.</b></p>' if p.review_required else ""
    sections = []
    for title, statuses in [("Findings", ("non_compliant", "gap")), ("Human review queue", ("insufficient_evidence",)),
                            ("Compliant requirements", ("compliant",)), ("Not applicable / not assessed", ("not_applicable", "not_assessed"))]:
        chosen = [r for r in report.results if r.verdict.status in statuses]
        if chosen:
            sections.append(f"<h2>{title} ({len(chosen)})</h2>" + "\n".join(_requirement(r) for r in chosen))
    u = report.usage
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Compliance audit: {_e(report.app['name'])} / {_e(report.policy['name'])}</title>
<style>{CSS}</style></head><body>
<h1>Compliance audit — {_e(report.policy['title'])}</h1>
<p class="meta">Application <code>{_e(report.app['name'])}</code> ({report.app['files']} files) · policy <code>{_e(report.policy['name'])}</code>
({report.policy['clauses']} clauses) · audit <code>{_e(report.audit_id)}</code> · {_e(report.created_at)} · compliance-auditor {_e(report.tool_version)} · LLM {_e(llm)}</p>
{halt}
<div class="cards">{cards}</div>
<h2>System profile</h2>
<table><tr><th>Risk tier</th><th>Basis</th><th>Interacts with people</th><th>Generates content</th><th>Personal data</th><th>Automated decisions</th><th>Determined by</th></tr>
<tr><td><b>{_e(p.risk_tier)}</b></td><td>{_e(p.risk_basis)}</td><td>{p.flags.get('interacts_with_humans')}</td><td>{p.flags.get('generates_synthetic_content')}</td>
<td>{p.flags.get('processes_personal_data')}</td><td>{p.flags.get('automated_decisions')}</td><td>{_e(p.method)}</td></tr></table>
<p>{_e(p.rationale)}</p>{review}<ul>{profile_cites}</ul>
<h2>Traceability matrix</h2>
<table><tr><th>Requirement</th><th>Title</th><th>Status</th><th>Evidence or gap</th><th>Checked by</th></tr>{rows}</table>
{''.join(sections)}
<h2>Audit trail</h2>
<p class="meta">Policy sha256 <code>{_e(report.policy['sha256'])}</code> · application fingerprint <code>{_e(report.app['fingerprint'])}</code><br>
LLM: {u.calls} calls ({u.failed_calls} failed, {u.invalid_replies} invalid), {u.prompt_tokens}+{u.completion_tokens} tokens, {u.seconds:.0f}s ·
audit time {report.seconds:.1f}s · settings {_e(json.dumps({k: v for k, v in report.settings.items() if k != 'opa'}))}</p>
</body></html>
"""
