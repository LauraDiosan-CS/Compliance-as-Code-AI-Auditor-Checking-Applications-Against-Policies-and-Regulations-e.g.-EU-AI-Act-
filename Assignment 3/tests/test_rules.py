from compliance_auditor.evidence.iac import attribute_line, block_end, parse_iac
from compliance_auditor.evidence.workspace import Workspace
from compliance_auditor.rules import RuleCatalog, RuleEngine
from conftest import requires_opa


def _engine(app):
    ws = Workspace(app)
    return RuleEngine(RuleCatalog.load(), ws, parse_iac(ws))


def test_hcl_block_and_nested_attribute_lines():
    lines = [
        'resource "aws_security_group" "db" {',
        '  ingress {',
        '    description = "a } brace in a string"',
        '    cidr_blocks = ["10.0.0.0/8"]',
        '  }',
        '  ingress {',
        '    cidr_blocks = ["0.0.0.0/0"]',
        '  }',
        '}',
    ]
    assert block_end(lines, 0) == 8
    assert attribute_line(lines, 0, 8, ["ingress", 1, "cidr_blocks"]) == 7


def test_terraform_and_kubernetes_are_normalized_with_lines(hr_app):
    model = parse_iac(Workspace(hr_app))
    log_group = next(r for r in model.resources if r["address"] == "aws_cloudwatch_log_group.decisions")
    assert log_group["attributes"]["retention_in_days"] == 30
    assert (log_group["file"], log_group["start_line"]) == ("infra/main.tf", 72)
    assert model.k8s_objects[0]["kind"] == "Deployment" and not model.errors


@requires_opa
def test_rego_rules_cite_the_violating_line(hr_app):
    engine = _engine(hr_app)
    (retention,) = engine.run(["rego.log_retention"])
    assert retention.outcome == "fail"
    assert [(c.file, c.start_line, c.quote) for c in retention.citations] == [("infra/main.tf", 74, "retention_in_days = 30")]
    (ingress,) = engine.run(["rego.no_open_ingress"])
    assert ingress.outcome == "fail" and ingress.citations[0].start_line == 68
    verdict = RuleEngine.decide(engine.run(["rego.storage_encryption"]))
    assert verdict.status == "non_compliant"  # the bucket is encrypted, the database is not


@requires_opa
def test_rego_rule_without_matching_resources_is_inconclusive(chatbot_app):
    (outcome,) = _engine(chatbot_app).run(["rego.db_not_public"])
    assert outcome.outcome == "inconclusive"
    assert RuleEngine.decide([outcome]) is None


@requires_opa
def test_rego_rules_catch_defaults_multi_stage_builds_and_standalone_ingress_rules(tmp_path):
    infra = tmp_path / "producție"  # OPA's UTF-8 output must still map back to the file
    infra.mkdir()
    (infra / "main.tf").write_text(
        'resource "azurerm_log_analytics_workspace" "logs" {\n  name = "logs"\n}\n'
        'resource "aws_security_group" "app" {\n  name = "app"\n}\n'
        'resource "aws_vpc_security_group_ingress_rule" "ssh" {\n  security_group_id = aws_security_group.app.id\n'
        '  cidr_ipv4 = "0.0.0.0/0"\n  from_port = 22\n  to_port = 22\n  ip_protocol = "tcp"\n}\n', encoding="utf-8")
    (tmp_path / "Dockerfile").write_text('FROM python:3.12 AS build\nUSER builder\nFROM python:3.12-slim\nCMD ["app"]\n',
                                         encoding="utf-8")
    outcomes = {o.rule_id: o for o in _engine(tmp_path).run(
        ["rego.log_retention", "rego.docker_non_root", "rego.no_open_ingress"])}
    assert {o.outcome for o in outcomes.values()} == {"fail"}
    assert "30 days" in outcomes["rego.log_retention"].message  # unset means the 30-day default, not "never expire"
    assert outcomes["rego.docker_non_root"].citations[0].start_line == 3  # the final stage runs as root
    (ssh,) = outcomes["rego.no_open_ingress"].citations
    assert (ssh.file, ssh.quote) == ("producție/main.tf", 'cidr_ipv4 = "0.0.0.0/0"')


HELM_DEPLOYMENT = """\
{{- if .Values.enabled }}
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "app.fullname" . }}
  labels:
    {{- include "app.labels" . | nindent 4 }}
spec:
  template:
    spec:
      containers:
        - name: app
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          {{- with .Values.securityContext }}
          securityContext:
            {{- toYaml . | nindent 12 }}
          {{- end }}
        - name: sidecar
          image: busybox
{{- end }}
"""


@requires_opa
def test_helm_templates_are_parsed_with_their_line_numbers_and_values_stay_unknown(tmp_path):
    (tmp_path / "templates").mkdir()
    (tmp_path / "templates" / "deployment.yaml").write_text(HELM_DEPLOYMENT, encoding="utf-8")
    (outcome,) = _engine(tmp_path).run(["rego.k8s_non_root"])
    # The app container's securityContext comes from values.yaml: undecidable. The sidecar has none at all.
    assert outcome.outcome == "fail" and "container sidecar" in outcome.message
    assert "container app " not in outcome.message
    (citation,) = outcome.citations
    assert (citation.start_line, citation.quote) == (18, "- name: sidecar")


def test_unhashable_yaml_keys_do_not_stop_the_audit(tmp_path):
    (tmp_path / "pod.yaml").write_text("apiVersion: v1\nkind: Pod\nmetadata:\n  ? {a: 1}\n  : x\n", encoding="utf-8")
    model = parse_iac(Workspace(tmp_path))
    assert model.k8s_objects[0]["kind"] == "Pod" and not model.errors


def test_yaml_rules(hr_app, chatbot_app):
    hr = _engine(hr_app)
    (current,) = hr.run(["yaml.model_card_current"])
    assert current.outcome == "fail" and {c.file for c in current.citations} == {"MODEL_CARD.md", "config/model.yaml"}
    (secrets,) = hr.run(["yaml.no_hardcoded_secrets"])
    assert secrets.outcome == "fail" and secrets.citations[0].file == "config/settings.py"
    (clean,) = _engine(chatbot_app).run(["yaml.no_hardcoded_secrets"])
    assert clean.outcome == "pass" and clean.absence_check
    verdict = RuleEngine.decide(hr.run(["yaml.instructions_for_use_present"]))
    assert verdict.status == "gap"


def test_catalog_offers_heuristic_matches_to_the_mapper():
    catalog = RuleCatalog.load()
    ids = [rule.id for rule, _ in catalog.candidates("Audit logs must be retained for at least 180 days.")]
    assert "rego.log_retention" in ids
