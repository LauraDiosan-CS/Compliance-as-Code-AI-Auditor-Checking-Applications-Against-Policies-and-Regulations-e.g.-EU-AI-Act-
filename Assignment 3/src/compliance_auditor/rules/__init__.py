"""Rule Engine facade: runs the deterministic rules of a plan and turns conclusive outcomes into a verdict."""

from __future__ import annotations

from ..evidence.iac import IaCModel
from ..evidence.workspace import Workspace
from ..models import RuleOutcome, Verdict
from .catalog import Rule, RuleCatalog
from .rego_engine import RegoEngine, find_opa
from .yaml_engine import evaluate_yaml_rule

__all__ = ["Rule", "RuleCatalog", "RuleEngine", "find_opa"]


class RuleEngine:
    def __init__(self, catalog: RuleCatalog, ws: Workspace, iac: IaCModel, opa_path: str | None = None):
        self.catalog, self.ws, self.iac = catalog, ws, iac
        self.rego = RegoEngine(catalog.rego_files, opa_path)

    def run(self, rule_ids: list[str]) -> list[RuleOutcome]:
        outcomes = []
        for rule_id in rule_ids:
            rule = self.catalog.get(rule_id)
            if rule is None or rule.type == "llm":
                continue
            if rule.type == "rego":
                outcomes.append(self.rego.outcome(rule, self.iac, self.ws))
            else:
                outcomes.append(evaluate_yaml_rule(rule, self.ws))
        return outcomes

    @staticmethod
    def decide(outcomes: list[RuleOutcome]) -> Verdict | None:
        """A verdict when at least one rule is conclusive, None when the requirement needs investigation."""
        fails = [o for o in outcomes if o.outcome == "fail"]
        passes = [o for o in outcomes if o.outcome == "pass"]
        if fails:
            status = "non_compliant" if any(o.on_fail == "non_compliant" for o in fails) else "gap"
            return Verdict(
                status=status, method="rule", rationale=" | ".join(o.message for o in fails),
                citations=[c for o in fails for c in o.citations], confidence=1.0,
            )
        if passes:
            return Verdict(
                status="compliant", method="rule", rationale=" | ".join(o.message for o in passes),
                citations=[c for o in passes for c in o.citations], confidence=1.0,
            )
        return None
