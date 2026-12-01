import pytest

from compliance_auditor.agents.common import infer_kind, infer_scope
from compliance_auditor.policy import load_policy
from conftest import POLICIES


def test_regulation_articles_paragraphs_and_points():
    policy = load_policy(POLICIES / "eu_ai_act_core.md")
    ids = [c.clause_id for c in policy.clauses]
    assert ids[:4] == ["Art. 4", "Art. 5(1)(a)", "Art. 5(1)(c)", "Art. 5(1)(f)"]
    assert "Art. 14(4)(d)" in ids and "Art. 14(4)" not in ids  # the paragraph only introduces its points
    point = next(c for c in policy.clauses if c.clause_id == "Art. 14(4)(e)")
    assert point.text.startswith("The high-risk AI system shall be provided")  # intro carried into the point
    assert "'stop' button" in point.text


def test_internal_policy_keeps_explicit_ids_and_drops_prose(tmp_path):
    policy = load_policy(POLICIES / "internal_responsible_ai.md")
    assert [c.clause_id for c in policy.clauses] == [f"RAI-{i:02d}" for i in range(1, 15)]


def test_generic_policy_uses_normative_sentences(tmp_path):
    path = tmp_path / "policy.md"
    path.write_text("# Data policy\n\n## Logging\n\nLogs are useful.\n\n- Logs must be kept for one year.\n- Nice to have dashboards.\n",
                    encoding="utf-8")
    policy = load_policy(path)
    assert [(c.clause_id, c.text) for c in policy.clauses] == [("Logging ¶1", "Logs must be kept for one year.")]


def test_structured_checklist_links_rules():
    policy = load_policy(POLICIES / "security_baseline_checklist.yaml")
    assert policy.format == "yaml"
    assert policy.structured_requirements[3]["rule_ids"] == ["rego.k8s_non_root", "rego.docker_non_root"]


def test_duplicate_clause_ids_are_rejected(tmp_path):
    path = tmp_path / "dup.md"
    path.write_text("- **X-1** Must do A.\n- **X-1** Must do B.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load_policy(path)


def test_layout_of_regulation_texts_copied_with_blank_lines(tmp_path):
    path = tmp_path / "act.md"
    path.write_text(
        "## Article 4\n\nProviders shall take measures.\n\nThis applies to staff.\n\n"
        "## Article 5\n\n1. The following AI practices shall be prohibited:\n\n(c) social scoring;\n\n"
        "(h) real-time remote biometric identification, unless strictly necessary for one of the following objectives:\n\n"
        "(i) the targeted search for victims;\n\n(ii) the prevention of a threat;\n\n(iii) the localisation of a suspect.\n",
        encoding="utf-8")
    clauses = {c.clause_id: c.text for c in load_policy(path).clauses}
    assert list(clauses) == ["Art. 4", "Art. 5(1)(c)", "Art. 5(1)(h)"]
    assert clauses["Art. 4"] == "Providers shall take measures. This applies to staff."
    assert infer_kind(clauses["Art. 5(1)(c)"]) == "prohibition"  # the intro survives the blank line
    assert clauses["Art. 5(1)(h)"].endswith("(iii) the localisation of a suspect.")  # exceptions stay in the point


@pytest.mark.parametrize("text, expected", [
    ("High-risk AI systems shall technically allow for the automatic recording of events", ["high_risk"]),
    ("AI systems intended to interact directly with natural persons", ["interacts_with_humans"]),
    ("a decision based solely on automated processing, including profiling", ["automated_decisions"]),
    ("Every production AI service must have a kill switch that disables automated decisions", []),
])
def test_scope_is_taken_only_from_explicit_phrases(text, expected):
    assert infer_scope(text) == expected


def test_prohibition_kind_needs_prohibition_language():
    assert infer_kind("The following AI practices shall be prohibited: (c) social scoring") == "prohibition"
    assert infer_kind("examination of biases that lead to discrimination prohibited under Union law") == "obligation"
