"""Agent 2 — Risk Classifier: EU AI Act risk tier and system profile, with verified citations."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from ..evidence.tools import EvidenceLedger, render_item
from ..models import PROFILE_FLAGS, Citation, SystemProfile
from ..verifier import verify_citation
from .common import AgentContext

SYSTEM = (
    "You are the Risk Classifier of an AI compliance audit team. You classify the audited application under the EU "
    "AI Act risk tiers using only the repository excerpts provided, and you cite the lines that justify your answer. "
    "Reply with one compact JSON object on a single line and nothing else."
)

CRITERIA = """EU AI Act risk tiers (choose the most severe one that applies):
PROHIBITED (Art. 5): subliminal, manipulative or deceptive techniques causing significant harm; exploiting
vulnerabilities of age, disability or social or economic situation; social scoring (evaluating or classifying people
over time based on social behaviour or personal characteristics, leading to detrimental or unfavourable treatment);
predicting criminal offences solely from profiling; untargeted scraping of facial images; emotion recognition in the
workplace or in education; biometric categorisation inferring sensitive attributes.
HIGH-RISK (Art. 6, Annex III), by Annex III point: 1 biometric identification, categorisation or emotion
recognition; 2 safety components of critical infrastructure; 3 education (admission, grading, proctoring);
4(a) recruitment: screening or filtering job applications, evaluating candidates; 4(b) promotion, termination, task
allocation or performance monitoring of workers; 5(a) eligibility for public assistance benefits; 5(b)
creditworthiness and credit scoring; 5(c) life and health insurance pricing; 5(d) emergency call triage; 6 law
enforcement; 7 migration, asylum and border control; 8 administration of justice and democratic processes.
A system used for one of these purposes stays high-risk when a human reviews or approves its output, and a system
that profiles people (e.g. scores credit applicants or ranks job candidates) is always high-risk (Art. 6(3)).
LIMITED RISK (Art. 50): systems that interact directly with people (chatbots) or that generate synthetic text,
images, audio or video, when not high-risk.
MINIMAL RISK: everything else."""

USER = """Application: {name}
Files by kind: {kinds}

Repository excerpts:
{excerpts}

{criteria}

Decide:
- risk_tier: "prohibited" | "high" | "limited" | "minimal"
- risk_basis: the matching article or Annex III point of the list above and a short reason, in the form
  "Annex III point <point>: <what the system does>" (or "Art. 5(1)(<letter>): ...", "Art. 50: ...")
- interacts_with_humans: people converse with the AI system directly (chat widget, voice assistant). Sending
  e-mails or showing scores in a dashboard does NOT count.
- generates_synthetic_content: the AI system generates text, images, audio or video (e.g. with a language model).
  Filling an e-mail template does NOT count.
- processes_personal_data: the system processes information about identifiable people (e.g. customers, applicants,
  employees or citizens)
- automated_decisions: the system itself takes decisions about people without a human deciding
- rationale: 1-2 sentences
- citations: 1-3 lines from the excerpts that justify the tier, quoting the exact text of each line

JSON format: {{"risk_tier": "...", "risk_basis": "...", "interacts_with_humans": false, "generates_synthetic_content": false, "processes_personal_data": false, "automated_decisions": false, "rationale": "...", "citations": [{{"file": "...", "start_line": 1, "end_line": 1, "quote": "..."}}]}}"""


class _Cite(BaseModel):
    file: str
    start_line: int
    end_line: int
    quote: str


class _Reply(BaseModel):
    risk_tier: Literal["prohibited", "high", "limited", "minimal"]
    risk_basis: str
    interacts_with_humans: bool
    generates_synthetic_content: bool
    processes_personal_data: bool
    automated_decisions: bool
    rationale: str
    citations: list[_Cite]


SEVERITY = {"minimal": 0, "limited": 1, "high": 2, "prohibited": 3}


PROHIBITED_PATTERNS = [
    ("Art. 5(1)(c): social scoring of natural persons",
     r"social (scor|credit)|civic trust score|trust score|social media activity.{0,120}(score|eligib|priorit)"),
    ("Art. 5(1)(f): emotion recognition in the workplace or education",
     r"emotion (recognition|detection).{0,80}(employee|worker|workplace|student|classroom|applicant)"),
    ("Art. 5(1)(a): manipulative or deceptive techniques", r"subliminal|manipulat\w+ (users|people|customers|behaviou?r)"),
    ("Art. 5(1)(e): untargeted scraping of facial images", r"scrap\w+ .{0,30}(facial|face) images"),
]
HIGH_RISK_PATTERNS = [
    ("Annex III point 4: employment, recruitment and screening of job applications",
     r"job applica|recruit|candidate (screening|ranking)|screens? .{0,20}(cvs?|resumes?|applications)|hiring"),
    ("Annex III point 5(b): creditworthiness and credit scoring", r"credit ?scor|creditworth|loan (approval|eligibility)"),
    ("Annex III point 3: education and vocational training", r"exam proctor|admission decision|grading students|student assessment"),
    ("Annex III point 1: biometric identification", r"biometric identif|facial recognition|face recognition"),
    ("Annex III point 5(a): eligibility for public assistance benefits",
     r"eligib\w+ (for|of) .{0,40}(public|social|discretionary) (assistance|benefits)"),
    ("Annex III point 5(c): life and health insurance pricing", r"(life|health) insurance (pricing|premium|risk)"),
]
FLAG_PATTERNS = {
    "interacts_with_humans": r"chatbot|chat widget|chat assistant|conversational|virtual assistant|you are chatting",
    "generates_synthetic_content": r"large language model|\bllm\b|generat\w+ (text|images?|answers?|responses|content)|gpt-",
    "processes_personal_data": r"personal data|\bpii\b|e-?mail address|phone number|\bcvs?\b|order number|residents?\b",
    "automated_decisions": r"rejected automatically|automatically reject|auto-?reject|without human review|decide on eligibility",
}


def _description_files(ws) -> tuple[list[str], list[str], list[str]]:
    """READMEs, model/system cards and datasheets, other documentation: the order in which a system is described."""
    readmes = [f for f in ws.files if f.rsplit("/", 1)[-1].lower().startswith("readme")]
    cards = [f for f in ws.files if any(k in f.lower() for k in ("model_card", "system_card", "datasheet", "data_statement"))]
    docs = [f for f in ws.files_of_kind("docs", "adr") if f not in readmes + cards]
    return readmes, cards, docs


def _excerpts(ctx: AgentContext, ledger: EvidenceLedger, budget: int = 6500) -> list:
    ws = ctx.ws
    readmes, cards, docs = _description_files(ws)
    items, used = [], 0
    for rel, limit in [(f, 60) for f in readmes] + [(f, 40) for f in cards] + [(f, 25) for f in docs]:
        lines = ws.lines(rel)[:limit]
        text = "\n".join(lines)
        if not text.strip():
            continue
        if used + len(text) > budget:
            if items:
                break
            text = text[:budget]
        items.append(ledger.add(rel, 1, max(1, len(text.splitlines())), text, "profile"))
        used += len(text)
    return items


def heuristic_profile(ctx: AgentContext) -> SystemProfile:
    ws = ctx.ws
    readmes, cards, docs = _description_files(ws)
    described = readmes + cards + docs
    files = described + [f for f in ws.files_of_kind("python", "javascript", "template", "config") if f not in described]
    hits: dict[str, tuple[str, int, str]] = {}
    patterns = [(f"prohibited::{b}", p) for b, p in PROHIBITED_PATTERNS] + [(f"high::{b}", p) for b, p in HIGH_RISK_PATTERNS]
    patterns += [(f"flag::{f}", p) for f, p in FLAG_PATTERNS.items()]
    for rel in files:
        for number, line in enumerate(ws.lines(rel), 1):
            for key, pattern in patterns:
                if key not in hits and re.search(pattern, line, re.I):
                    hits[key] = (rel, number, line.strip())
    flags = {flag: f"flag::{flag}" in hits for flag in PROFILE_FLAGS}
    prohibited = [k for k in hits if k.startswith("prohibited::")]
    high = [k for k in hits if k.startswith("high::")]
    if prohibited:
        tier, basis, keys = "prohibited", prohibited[0].split("::", 1)[1], prohibited
    elif high:
        tier, basis, keys = "high", high[0].split("::", 1)[1], high
    elif flags["interacts_with_humans"] or flags["generates_synthetic_content"]:
        tier, basis = "limited", "Art. 50: interacts with people or generates synthetic content"
        keys = [f"flag::{f}" for f in ("interacts_with_humans", "generates_synthetic_content") if flags[f]]
    else:
        tier, basis, keys = "minimal", "no prohibited, high-risk or transparency trigger found", []
    citations = [Citation(file=r, start_line=n, end_line=n, quote=q, verified=True) for r, n, q in (hits[k] for k in keys[:4])]
    return SystemProfile(
        risk_tier=tier, risk_basis=basis, flags=flags, citations=citations, method="heuristic",
        rationale="Keyword detector over the repository documentation and code: " + (basis if keys else "no trigger matched."),
    )


def classify_system(ctx: AgentContext) -> SystemProfile:
    fallback = heuristic_profile(ctx)
    if ctx.llm is None:
        return fallback
    ledger = EvidenceLedger()
    shown = _excerpts(ctx, ledger)
    kinds = ", ".join(f"{k}: {len(v)}" for k, v in ctx.ws.inventory().by_kind.items())
    user = USER.format(
        name=ctx.ws.name, kinds=kinds, excerpts="\n\n".join(render_item(i, max_lines=60) for i in shown), criteria=CRITERIA
    )
    reply = ctx.ask("risk_classifier", SYSTEM, user, _Reply, max_tokens=450)
    if reply is None:
        return fallback
    checked = []
    for c in reply.citations:
        item = ledger.get(c.file) if re.fullmatch(r"\[?E\d+\]?", c.file.strip()) else None  # models cite excerpt ids
        citation = Citation(file=item.file if item else c.file, start_line=c.start_line,
                            end_line=c.end_line or c.start_line, quote=c.quote)
        checked.append(verify_citation(ctx.ws, citation, shown))
    citations = [c for c in checked if c.verified]
    if reply.risk_tier in ("prohibited", "high") and not citations:
        fallback.rationale += f" (The LLM proposed '{reply.risk_tier}' without a verifiable citation; discarded.)"
        return fallback
    flags = {flag: bool(getattr(reply, flag)) for flag in PROFILE_FLAGS}
    # Conservative scoping: the tier and the flags decide which obligations are audited at all. The model may widen
    # the scope, but narrowing it below what the detector found in a line of the repository would silently drop
    # obligations, so the detector's finding is kept and a human confirms the classification.
    lowered = fallback.risk_tier in ("prohibited", "high") and SEVERITY[reply.risk_tier] < SEVERITY[fallback.risk_tier]
    kept_flags = [flag for flag in PROFILE_FLAGS if fallback.flags.get(flag) and not flags[flag]]
    if lowered or kept_flags:
        notes = []
        if lowered:
            notes.append(f"The Risk Classifier proposed '{reply.risk_tier}' ({reply.risk_basis}), but the keyword "
                         f"detector found a {fallback.risk_tier} trigger ({fallback.risk_basis}): the stricter tier is used.")
        if kept_flags:
            notes.append(f"The keyword detector found evidence for {', '.join(kept_flags)}, which the model denied: kept.")
        return SystemProfile(
            risk_tier=fallback.risk_tier if lowered else reply.risk_tier,
            risk_basis=fallback.risk_basis if lowered else (reply.risk_basis or reply.risk_tier),
            flags={flag: flags[flag] or flag in kept_flags for flag in PROFILE_FLAGS},
            citations=(fallback.citations if lowered else []) + citations, method="guardrail", review_required=True,
            rationale=" ".join([(reply.rationale or "").strip()] + notes
                               + ["A scope narrower than the detector's findings needs human confirmation."]).strip(),
        )
    note = "" if fallback.risk_tier == reply.risk_tier else f" Keyword detector suggested '{fallback.risk_tier}'."
    return SystemProfile(
        risk_tier=reply.risk_tier, risk_basis=reply.risk_basis or reply.risk_tier, flags=flags,
        rationale=(reply.rationale or "").strip() + note, citations=citations, method="llm",
    )
