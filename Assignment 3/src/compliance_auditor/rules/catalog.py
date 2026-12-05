"""Rule catalog: Rego policies (OPA METADATA annotations), structural YAML rules and natural-language rules."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from ..evidence.search import BM25, tokenize

DEFAULT_RULES_DIR = Path(__file__).resolve().parents[3] / "rules"


class Rule(BaseModel):
    id: str
    type: Literal["rego", "yaml", "llm"]
    title: str
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    # Regex over a requirement's text: when it matches, the offline (no-LLM) mapper selects this rule.
    applies_when: str | None = None
    on_fail: Literal["non_compliant", "gap"] = "non_compliant"
    absence_check: bool = False
    package: str | None = None
    source: str = ""
    check: dict | None = None
    criteria: str = ""
    search_terms: list[str] = Field(default_factory=list)
    target_paths: list[str] = Field(default_factory=list)
    offline: dict | None = None

    def catalog_line(self) -> str:
        return f"- {self.id} [{self.type}] {self.title}: {self.description}".strip()


def _rego_metadata(path: Path) -> Rule:
    text = path.read_text(encoding="utf-8")
    package = re.search(r"^package\s+([\w.]+)", text, re.M)
    lines = text.splitlines()
    block: list[str] = []
    if "# METADATA" in lines:
        for line in lines[lines.index("# METADATA") + 1:]:
            if not line.startswith("#"):
                break
            block.append(line[2:] if line.startswith("# ") else line[1:])
    meta = yaml.safe_load("\n".join(block)) or {}
    custom = meta.get("custom") or {}
    if "id" not in custom or not package:
        raise ValueError(f"{path}: a Rego rule needs a package and a METADATA custom.id")
    return Rule(
        id=custom["id"], type="rego", title=meta.get("title", custom["id"]), description=meta.get("description", ""),
        tags=custom.get("tags", []), applies_when=custom.get("applies_when"), on_fail=custom.get("on_fail", "non_compliant"),
        absence_check=custom.get("absence_check", False), package=package.group(1), source=str(path),
        criteria=custom.get("criteria", ""), search_terms=custom.get("search_terms", []),
    )


class RuleCatalog:
    def __init__(self, rules: list[Rule], rego_files: list[Path]):
        ids = [r.id for r in rules]
        duplicates = {i for i in ids if ids.count(i) > 1}
        if duplicates:
            raise ValueError(f"duplicate rule ids: {sorted(duplicates)}")
        self.rules = {r.id: r for r in rules}
        self.rego_files = rego_files
        self._order = list(self.rules)
        self._bm25 = BM25([
            tokenize(" ".join([r.title, r.description, " ".join(r.tags), r.criteria, " ".join(r.search_terms)]))
            for r in self.rules.values()
        ])

    @classmethod
    def load(cls, directories: list[str | Path] | None = None) -> "RuleCatalog":
        rules, rego_files = [], []
        for directory in [Path(d) for d in (directories or [DEFAULT_RULES_DIR])]:
            if not directory.is_dir():
                raise FileNotFoundError(f"rules directory not found: {directory}")
            for path in sorted(directory.rglob("*.rego")):
                if path.name.endswith("_test.rego"):
                    continue
                rules.append(_rego_metadata(path))
                rego_files.append(path)
            for path in sorted(list(directory.rglob("*.yaml")) + list(directory.rglob("*.yml"))):
                data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
                for entry in data.get("rules", []):
                    rules.append(Rule(source=str(path), **entry))
        return cls(rules, rego_files)

    def get(self, rule_id: str) -> Rule | None:
        return self.rules.get(rule_id)

    def __len__(self) -> int:
        return len(self.rules)

    def candidates(self, text: str, k: int = 8) -> list[tuple[Rule, float]]:
        scores = self._bm25.scores(tokenize(text))
        ranked = sorted(zip(self._order, scores), key=lambda pair: -pair[1])
        chosen = [(self.rules[rid], score) for rid, score in ranked[:k] if score > 0]
        # Rules whose applies_when matches are always offered to the mapper, even if BM25 ranks them low.
        for rule in self.heuristic_matches(text):
            if rule.id not in {r.id for r, _ in chosen}:
                chosen.append((rule, 0.0))
        return chosen

    def heuristic_matches(self, text: str) -> list[Rule]:
        return [r for r in self.rules.values() if r.applies_when and re.search(r.applies_when, text, re.I | re.S)]
