"""End to end: CLI, report files, CI gate and the offline evaluation suite."""

import json

from compliance_auditor.cli import main
from compliance_auditor.eval import run_suite
from compliance_auditor.models import AuditReport
from conftest import DEMO, POLICIES, ROOT, requires_opa


@requires_opa
def test_cli_audit_writes_all_reports_and_fails_the_gate(tmp_path):
    code = main(["audit", "--policy", str(POLICIES / "internal_responsible_ai.md"), "--app", str(DEMO / "hr_screening"),
                 "--out", str(tmp_path), "--fail-on", "non_compliant", "--quiet"])
    assert code == 2
    stem = tmp_path / "hr_screening__internal_responsible_ai"
    report = AuditReport.model_validate_json(stem.with_suffix(".json").read_text(encoding="utf-8"))
    markdown = stem.with_suffix(".md").read_text(encoding="utf-8")
    assert "## Traceability matrix" in markdown
    assert all(r.requirement.id in markdown for r in report.results)
    assert stem.with_suffix(".html").read_text(encoding="utf-8").startswith("<!doctype html>")
    retention = next(r for r in report.results if r.requirement.id == "RAI-02")
    assert retention.verdict.status == "non_compliant" and "infra/main.tf:74" in markdown


@requires_opa
def test_cli_gate_passes_when_no_status_matches(tmp_path):
    code = main(["audit", "--policy", str(POLICIES / "security_baseline_checklist.yaml"), "--app", str(DEMO / "hr_screening"),
                 "--out", str(tmp_path), "--fail-on", "not_assessed", "--formats", "json", "--quiet"])
    assert code == 0


@requires_opa
def test_offline_evaluation_suite(tmp_path):
    metrics = run_suite(ROOT / "evaluation" / "suite.yaml", tmp_path, label="offline", log=lambda m: None)
    assert metrics["clauses"] == 118 and metrics["matched"] == 1.0
    assert metrics["accuracy"] >= 0.9 and metrics["risk_tier_accuracy"] == 1.0
    assert json.loads((tmp_path / "metrics.json").read_text(encoding="utf-8"))["label"] == "offline"
    assert (tmp_path / "reports" / "citizen_score__eu_ai_act_core.md").is_file()
