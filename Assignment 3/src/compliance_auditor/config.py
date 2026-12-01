"""Run settings of an audit (budgets of the agentic loops)."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class AuditSettings:
    max_steps: int = 3          # tool calls the Evidence Investigator may choose per investigation round
    max_attempts: int = 2       # investigation rounds per requirement (verifier / critic feedback loops)
    critic: bool = True         # run the Critic on LLM verdicts (see critic_all)
    critic_all: bool = False    # False: only "compliant" verdicts (a false pass is the costliest audit error)
    analyst_batch: int = 4      # policy clauses per Policy Analyst call
    max_evidence: int = 8       # evidence items shown to the judge
    evidence_chars: int = 7000  # character budget of the evidence shown to the judge
    think_judge: bool = False   # let reasoning models think before judging (slower)

    def as_dict(self) -> dict:
        return asdict(self)
