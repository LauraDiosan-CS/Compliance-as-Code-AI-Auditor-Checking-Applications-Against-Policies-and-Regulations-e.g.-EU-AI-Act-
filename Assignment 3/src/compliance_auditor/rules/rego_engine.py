"""Rego rules evaluated by the official Open Policy Agent CLI against the normalized IaC model.

Convention: each rule is a package `compliance.<name>` that defines a set `results`; every element is
an object with `outcome` ("pass" | "fail"), `msg` and a location (`file` + `start_line`/`end_line` + `path`
for Terraform, `file` + `doc_index` + `path` for Kubernetes, `file` + `line` for Dockerfiles).
No element at all means the rule found nothing to check (inconclusive).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..evidence.iac import IaCModel
from ..evidence.workspace import Workspace
from ..models import RuleOutcome
from .catalog import Rule

REPO_ROOT = Path(__file__).resolve().parents[3]


def find_opa() -> str | None:
    candidates = [os.environ.get("OPA_PATH"), shutil.which("opa")]
    for base in (Path.cwd(), REPO_ROOT):
        candidates += [str(base / "tools" / "opa.exe"), str(base / "tools" / "opa")]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


class RegoEngine:
    def __init__(self, rego_files: list[Path], opa_path: str | None = None):
        self.rego_files = rego_files
        self.opa = opa_path or find_opa()
        self._packages: dict[str, list[dict]] | None = None
        self.error: str | None = None if self.opa else "OPA binary not found (run `compliance-auditor setup-opa`)"

    def evaluate_all(self, input_doc: dict) -> dict[str, list[dict]]:
        """Evaluate every Rego package once; results are cached for the rest of the audit."""
        if self._packages is not None:
            return self._packages
        self._packages = {}
        if not self.opa or not self.rego_files:
            return self._packages
        with tempfile.TemporaryDirectory() as tmp:
            input_path = Path(tmp) / "input.json"
            input_path.write_text(json.dumps(input_doc, default=str), encoding="utf-8")
            command = [self.opa, "eval", "--format", "json", "--input", str(input_path)]
            for path in self.rego_files:
                command += ["--data", str(path)]
            command.append("data.compliance")
            process = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                     timeout=120)
        if process.returncode != 0 or not (process.stdout or "").strip():
            self.error = f"opa eval failed: {(process.stderr or process.stdout or 'no output').strip()[:800]}"
            return self._packages
        result = json.loads(process.stdout).get("result") or []
        tree = result[0]["expressions"][0]["value"] if result else {}

        def walk(node, prefix):
            if isinstance(node, dict):
                if "results" in node and isinstance(node["results"], list):
                    self._packages[prefix] = node["results"]
                for key, value in node.items():
                    if key != "results":
                        walk(value, f"{prefix}.{key}")

        walk(tree, "compliance")
        return self._packages

    def outcome(self, rule: Rule, iac: IaCModel, ws: Workspace) -> RuleOutcome:
        packages = self.evaluate_all(iac.opa_input())
        base = {"rule_id": rule.id, "engine": "rego", "on_fail": rule.on_fail, "absence_check": rule.absence_check}
        if self.error and rule.package not in packages:
            return RuleOutcome(outcome="error", message=self.error, **base)
        results = packages.get(rule.package, [])
        fails = [r for r in results if r.get("outcome") == "fail"]
        passes = [r for r in results if r.get("outcome") == "pass"]
        if fails:
            chosen, outcome = fails, "fail"
        elif passes:
            chosen, outcome = passes, "pass"
        else:
            return RuleOutcome(outcome="inconclusive", message=f"{rule.title}: no matching resources to check", **base)
        citations = [c for c in (iac.locate(ws, r) for r in chosen[:5]) if c is not None]
        messages = sorted({r.get("msg", "") for r in chosen if r.get("msg")})
        return RuleOutcome(outcome=outcome, message="; ".join(messages)[:1200] or rule.title, citations=citations, **base)
