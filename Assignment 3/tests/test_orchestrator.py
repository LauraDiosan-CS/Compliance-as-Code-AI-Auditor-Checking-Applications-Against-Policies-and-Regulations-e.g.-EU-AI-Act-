"""Control flow of the LangGraph orchestrator, driven by a scripted LLM (no model needed)."""

import json
import re
from types import SimpleNamespace

import pytest

from compliance_auditor.agents.critic import _cited
from compliance_auditor.config import AuditSettings
from compliance_auditor.evidence.workspace import Workspace
from compliance_auditor.llm import LLM
from compliance_auditor.llm.scripted import ScriptedBackend
from compliance_auditor.models import Citation, Verdict
from compliance_auditor.orchestrator import Auditor
from conftest import DEMO, POLICIES, requires_opa

POLICY = "# Test policy\n\n- **T-01** Every automated decision must be written to an audit log with its timestamp and the model version.\n"
GOOD_QUOTE = "logger.info(json.dumps(record))"


def _evidence_line(prompt: str, needle: str) -> tuple[str, int, str]:
    """(evidence id, line number, exact text) of the line containing `needle` in the evidence shown to the judge."""
    current = None
    for line in prompt.splitlines():
        header = re.match(r"^\[(E\d+)\] \S+ lines \d+-\d+$", line)
        if header:
            current = header.group(1)
            continue
        numbered = re.match(r"^\s*(\d+) \| (.*)$", line)
        if current and numbered and needle in numbered.group(2):
            return current, int(numbered.group(1)), numbered.group(2).strip()
    raise AssertionError(f"{needle!r} was not in the evidence shown to the judge")


class Team:
    """Scripted agents; the judge and critic follow the given reply sequences."""

    def __init__(self, judge=("good",), critic=(True,), finish_with_ids=False, cite_file_as_id=False, tier="high"):
        self.judge, self.critic = list(judge), list(critic)
        self.finish_with_ids, self.cite_file_as_id, self.tier = finish_with_ids, cite_file_as_id, tier

    def __call__(self, agent, messages, schema):
        user = messages[1]["content"]
        if agent == "policy_analyst":
            ids = re.findall(r"^\[([^\]]+)\]", user, re.M)
            return {"requirements": [{"clause_id": i, "title": "Decision logging", "search_hints": ["log_decision"],
                                      "text": "Every decision is logged with its timestamp and the model version."} for i in ids]}
        if agent == "risk_classifier":
            excerpt = re.search(r"^\[(E\d+)\] README\.md", user, re.M).group(1)
            return {"risk_tier": self.tier, "risk_basis": "Annex III point 4", "interacts_with_humans": False,
                    "generates_synthetic_content": False, "processes_personal_data": True, "automated_decisions": True,
                    "rationale": "Screens job applications.", "citations": [{
                        "file": excerpt if self.cite_file_as_id else "README.md", "start_line": 3, "end_line": 3,
                        "quote": "TalentRank screens and ranks job applications for recruiters at Acme Corp."}]}
        if agent == "rule_mapper":
            return {"rule_ids": ["nl.decision_logging"], "criteria": "decisions are logged", "search_terms": ["log_decision"],
                    "target_paths": ["src/"], "rationale": "needs judgment"}
        if agent == "investigator":
            if "read_file" in user.split("Searches done so far:")[1].split("Last observation:")[0]:
                ids = re.findall(r"^\[(E\d+)\] src/talentrank/audit_log\.py:", user, re.M)[:1] if self.finish_with_ids else []
                return {"thought": "enough", "action": "finish", "pattern": "", "path": "", "query": "", "start": 1, "end": 0, "evidence_ids": ids}
            return {"thought": "read the decision log", "action": "read_file", "pattern": "", "path": "src/talentrank/audit_log.py",
                    "query": "", "start": 1, "end": 20, "evidence_ids": []}
        if agent == "judge":
            kind = self.judge.pop(0)
            if kind == "invalid":
                return "I think it is compliant."
            evidence_id, line, text = _evidence_line(user, GOOD_QUOTE)
            quote = text if kind == "good" else "audit.write(everything_including_the_cv)"
            return {"status": "compliant", "citations": [{"evidence_id": evidence_id, "start_line": line, "end_line": line, "quote": quote}],
                    "rationale": "Each decision is logged.", "confidence": 0.9}
        if agent == "critic":
            supported = self.critic.pop(0)
            return {"is_supported": supported, "objection": "" if supported else "the line does not show the model version"}
        raise AssertionError(f"unexpected agent {agent}")


def _audit(tmp_path, team, policy_text=POLICY, **settings):
    policy = tmp_path / "policy.md"
    policy.write_text(policy_text, encoding="utf-8")
    llm = LLM(ScriptedBackend(team), max_retries=1)
    report = Auditor(policy, DEMO / "hr_screening", llm=llm, settings=AuditSettings(**settings)).run()
    (result,) = report.results
    return report, result


def test_hallucinated_citation_is_rejected_and_the_requirement_reinvestigated(tmp_path):
    report, result = _audit(tmp_path, Team(judge=["bad", "good"]))
    assert result.verdict.status == "compliant" and result.attempts == 2
    assert (result.citation_stats.proposed, result.citation_stats.verified, result.citation_stats.rejected) == (2, 1, 1)
    assert [c.quote for c in result.verdict.citations] == [GOOD_QUOTE]
    steps = [t.step for t in result.trace]
    assert steps.count("investigator") == 2 and steps[-1] == "critic"
    assert report.profile.method == "llm" and report.profile.citations[0].verified


def test_critic_rejection_sends_the_requirement_back(tmp_path):
    _, result = _audit(tmp_path, Team(judge=["good", "good"], critic=[False, True]))
    assert result.verdict.status == "compliant" and result.attempts == 2
    assert result.critic_notes == ["the line does not show the model version"]


def test_risk_classifier_cannot_lower_the_tier_below_a_detected_trigger(tmp_path):
    report, _ = _audit(tmp_path, Team(tier="limited"))
    assert (report.profile.risk_tier, report.profile.method, report.profile.review_required) == ("high", "guardrail", True)
    assert "proposed 'limited'" in report.profile.rationale


def test_verdict_still_unsupported_after_the_budget_goes_to_human_review(tmp_path):
    _, result = _audit(tmp_path, Team(judge=["good", "good"], critic=[False, False]))
    assert result.verdict.status == "insufficient_evidence" and result.verdict.review_required
    assert result.attempts == 2


def test_critic_is_shown_every_cited_line_whatever_the_citation_order(hr_app):
    ws = Workspace(hr_app)
    lines = ws.lines("infra/main.tf")
    verdict = Verdict(status="compliant", method="llm", rationale="r", citations=[
        Citation(file="infra/main.tf", start_line=n, end_line=n, quote=lines[n - 1]) for n in (74, 23, 50, 5, 62, 35)])
    marked = [int(line[1:].split("|")[0]) for line in _cited(SimpleNamespace(ws=ws), verdict).splitlines() if line.startswith(">")]
    assert marked == [5, 23, 35, 50, 62, 74]


def test_invalid_llm_replies_fall_back_to_the_deterministic_judge(tmp_path):
    report, result = _audit(tmp_path, Team(judge=["invalid", "invalid"]))
    assert result.verdict.method == "fallback" and result.verdict.review_required
    assert report.usage.fallbacks_by_agent == {"judge": 1} and report.usage.invalid_replies == 2


def test_investigator_finishing_with_chosen_evidence_and_excerpt_id_citations(tmp_path):
    report, result = _audit(tmp_path, Team(finish_with_ids=True, cite_file_as_id=True))
    assert [e.file for e in result.evidence] == ["src/talentrank/audit_log.py"]
    assert result.verdict.status == "compliant"
    assert report.profile.method == "llm" and report.profile.citations[0].file == "README.md"


class MapperTeam(Team):
    """The model plans a semantic rule together with a structural presence check that finds nothing."""

    def __init__(self, rule_ids, **kwargs):
        super().__init__(**kwargs)
        self.rule_ids = rule_ids

    def __call__(self, agent, messages, schema):
        if agent == "rule_mapper":
            return {"rule_ids": self.rule_ids, "criteria": "decisions are logged", "search_terms": ["log_decision"],
                    "target_paths": ["src/"], "rationale": "x"}
        return super().__call__(agent, messages, schema)


def test_a_failed_presence_check_does_not_overrule_the_judge(tmp_path):
    policy = POLICY.replace("model version.", "model version, as described in the instructions for use.")
    _, result = _audit(tmp_path, MapperTeam(["yaml.instructions_for_use_present", "nl.decision_logging"]), policy_text=policy)
    assert result.rule_outcomes[0].outcome == "fail"
    assert result.verdict.status == "compliant" and result.verdict.method == "llm"


@requires_opa
def test_a_deterministic_violation_stays_conclusive(tmp_path):
    _, result = _audit(tmp_path, MapperTeam(["rego.log_retention", "nl.decision_logging"]))
    assert result.verdict.status == "non_compliant" and result.verdict.method == "rule"
    assert not any(t.step == "judge" for t in result.trace)


def test_prohibited_system_halts_the_audit():
    report = Auditor(POLICIES / "eu_ai_act_core.md", DEMO / "citizen_score").run()
    status = {r.requirement.id: r.verdict.status for r in report.results}
    assert report.halted and report.profile.risk_tier == "prohibited"
    assert status["Art. 5(1)(c)"] == "non_compliant"
    assert status["Art. 12(1)"] == "not_assessed" and status["Art. 4"] == "not_assessed"


@requires_opa
def test_obligations_outside_the_system_scope_are_not_applicable(chatbot_app):
    report = Auditor(POLICIES / "eu_ai_act_core.md", chatbot_app).run()
    status = {r.requirement.id: r.verdict.status for r in report.results}
    assert report.profile.risk_tier == "limited"
    assert status["Art. 12(1)"] == "not_applicable" and status["Art. 50(1)"] == "compliant"
    disclosure = next(r for r in report.results if r.requirement.id == "Art. 50(1)")
    assert disclosure.verdict.citations[0].file == "src/helpbot/templates/chat.html"
