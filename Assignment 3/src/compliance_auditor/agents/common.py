"""Shared context and helpers of the six agents."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, TypeVar

from pydantic import BaseModel

from ..config import AuditSettings
from ..evidence.iac import IaCModel
from ..evidence.search import STOPWORDS, ChunkIndex
from ..evidence.workspace import Workspace
from ..llm import LLM, LLMError
from ..rules import RuleCatalog, RuleEngine

T = TypeVar("T", bound=BaseModel)


@dataclass
class AgentContext:
    ws: Workspace
    index: ChunkIndex
    iac: IaCModel
    catalog: RuleCatalog
    rules: RuleEngine
    settings: AuditSettings = field(default_factory=AuditSettings)
    llm: LLM | None = None
    log: Callable[[str], None] = lambda message: None

    def ask(
        self, agent: str, system: str, user: str, schema: type[T], *, think: bool = False, max_tokens: int | None = None
    ) -> T | None:
        """The model's reply, or None: no LLM configured or no valid reply, so use the deterministic path."""
        if self.llm is None:
            return None
        try:
            return self.llm.structured(agent, system, user, schema, think=think, max_tokens=max_tokens)
        except LLMError as exc:
            self.llm.note_fallback(agent)
            self.log(f"    [{agent}] no valid LLM reply, deterministic fallback ({exc})")
            return None

    @property
    def llm_calls(self) -> int:
        return self.llm.usage.calls if self.llm else 0


SCOPE_PATTERNS = {
    "high_risk": r"high[- ]risk",
    "interacts_with_humans": r"interact\w*\s+directly\s+with\s+natural\s+persons|interacting with an ai|user-facing ai|chatbot|conversational agent",
    "generates_synthetic_content": r"synthetic (audio|image|video|text|content)|generating synthetic|ai-generated content|deep ?fake",
    "processes_personal_data": r"personal data|data subjects?\b",
    "automated_decisions": r"solely on automated|automated individual decision|automated decision-making|profiling",
}


def infer_scope(text: str) -> list[str]:
    """Applicability conditions stated explicitly in a clause (keyword detector)."""
    return [tag for tag, pattern in SCOPE_PATTERNS.items() if re.search(pattern, text, re.I)]


def infer_kind(text: str) -> str:
    pattern = r"\b(shall|are|is) (be )?prohibited\b|\bprohibited (ai )?practices?\b|\bforbidden\b|\bbanned\b"
    return "prohibition" if re.search(pattern, text, re.I) else "obligation"


_LEGAL_NOISE = set(
    """shall system systems high risk provider providers deployer deployers natural persons person ensure appropriate
    relevant including particular regard accordance referred article paragraph point union law data measures following
    placing market putting service intended purpose purposes controller processor subject must least every each model
    where which there their such that this those with within without other also only time being made""".split()
)


def keywords(text: str, k: int = 6) -> list[str]:
    """Specific words of a clause, longest first (used as search hints when no LLM is available)."""
    seen, words = set(), []
    for word in re.findall(r"[A-Za-z][A-Za-z_\-]{3,}", text):
        lower = word.lower().strip("-_")
        if lower in STOPWORDS or lower in _LEGAL_NOISE or lower in seen:
            continue
        seen.add(lower)
        words.append(lower)
    return sorted(words, key=len, reverse=True)[:k]


def clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."
