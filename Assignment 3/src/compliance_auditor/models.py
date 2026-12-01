"""Data model shared by the agents, the orchestrator, the verifier and the report."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Status = Literal[
    "compliant",
    "non_compliant",
    "gap",
    "insufficient_evidence",
    "not_applicable",
    "not_assessed",
]
STATUSES: tuple[str, ...] = (
    "compliant",
    "non_compliant",
    "gap",
    "insufficient_evidence",
    "not_applicable",
    "not_assessed",
)
FINDING_STATUSES: tuple[str, ...] = ("non_compliant", "gap")

RiskTier = Literal["prohibited", "high", "limited", "minimal"]

# Characteristics of the audited system that decide which requirements apply.
PROFILE_FLAGS: tuple[str, ...] = (
    "interacts_with_humans",
    "generates_synthetic_content",
    "processes_personal_data",
    "automated_decisions",
)
# Tags a requirement can carry in `applies_to`; all of them must hold for it to apply.
SCOPE_TAGS: tuple[str, ...] = ("high_risk",) + PROFILE_FLAGS


class PolicyClause(BaseModel):
    clause_id: str
    heading: str = ""
    text: str


class PolicyDocument(BaseModel):
    name: str
    path: str
    sha256: str
    format: Literal["markdown", "text", "yaml", "json"]
    title: str
    clauses: list[PolicyClause]
    # Checklists / control frameworks already list their requirements (and possibly rules).
    structured_requirements: list[dict] | None = None


class Requirement(BaseModel):
    id: str
    clause_id: str
    title: str
    text: str
    source: str
    source_quote: str
    kind: Literal["obligation", "prohibition"] = "obligation"
    applies_to: list[str] = Field(default_factory=list)
    rule_ids: list[str] = Field(default_factory=list)
    search_hints: list[str] = Field(default_factory=list)
    derived_by: Literal["llm", "heuristic", "structured"] = "heuristic"


class Citation(BaseModel):
    file: str
    start_line: int
    end_line: int
    quote: str
    verified: bool = False
    note: str = ""


class EvidenceItem(BaseModel):
    id: str
    file: str
    start_line: int
    end_line: int
    text: str
    tool: str
    score: float | None = None


class ToolCall(BaseModel):
    tool: str
    args: dict
    summary: str


class RulePlan(BaseModel):
    rule_ids: list[str] = Field(default_factory=list)
    criteria: str = ""
    search_terms: list[str] = Field(default_factory=list)
    target_paths: list[str] = Field(default_factory=list)
    rationale: str = ""
    source: Literal["explicit", "llm", "heuristic"] = "heuristic"


class RuleOutcome(BaseModel):
    rule_id: str
    engine: Literal["rego", "yaml"]
    outcome: Literal["pass", "fail", "inconclusive", "error"]
    message: str
    citations: list[Citation] = Field(default_factory=list)
    # "absence" checks (e.g. "no hard-coded secrets") can pass without anything to cite.
    absence_check: bool = False
    on_fail: Literal["non_compliant", "gap"] = "non_compliant"


class Verdict(BaseModel):
    status: Status
    rationale: str
    citations: list[Citation] = Field(default_factory=list)
    confidence: float | None = None
    method: Literal["rule", "llm", "heuristic", "applicability", "halt", "fallback"]
    review_required: bool = False


class CitationStats(BaseModel):
    proposed: int = 0
    verified: int = 0
    relocated: int = 0
    rejected: int = 0


class TraceEvent(BaseModel):
    step: str
    detail: str
    llm_calls: int = 0
    seconds: float = 0.0


class RequirementResult(BaseModel):
    requirement: Requirement
    plan: RulePlan | None = None
    rule_outcomes: list[RuleOutcome] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    searched: list[ToolCall] = Field(default_factory=list)
    verdict: Verdict
    attempts: int = 0
    critic_notes: list[str] = Field(default_factory=list)
    citation_stats: CitationStats = Field(default_factory=CitationStats)
    trace: list[TraceEvent] = Field(default_factory=list)


class SystemProfile(BaseModel):
    risk_tier: RiskTier
    risk_basis: str
    flags: dict[str, bool]
    rationale: str
    citations: list[Citation] = Field(default_factory=list)
    method: Literal["llm", "heuristic", "guardrail"]
    review_required: bool = False


class AppInventory(BaseModel):
    root: str
    name: str
    files: list[str]
    by_kind: dict[str, list[str]]
    fingerprint: str


class LLMUsage(BaseModel):
    backend: str = "none"
    model: str = ""
    calls: int = 0
    failed_calls: int = 0
    invalid_replies: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0
    calls_by_agent: dict[str, int] = Field(default_factory=dict)
    fallbacks_by_agent: dict[str, int] = Field(default_factory=dict)


class AuditReport(BaseModel):
    schema_version: str = "1.0"
    audit_id: str
    created_at: str
    tool_version: str
    policy: dict
    app: dict
    profile: SystemProfile
    halted: bool = False
    halt_reason: str = ""
    results: list[RequirementResult]
    summary: dict[str, int]
    usage: LLMUsage
    settings: dict
    seconds: float
    trace: list[TraceEvent] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
