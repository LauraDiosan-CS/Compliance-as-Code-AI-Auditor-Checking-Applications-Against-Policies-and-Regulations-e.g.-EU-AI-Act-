# Compliance audit — GDPR — core obligations for applications that process personal data

**Application:** `credit_scoring` (19 files) · **Policy:** `gdpr_core` (11 clauses) · **Audit:** `90ef63f0de30` · **Date:** 2026-11-29T13:43:55+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **1 finding(s)**: 0 non-compliant, 1 gap(s); 0 compliant; 2 need human review; 8 not applicable.

## System profile

| Risk tier | Basis | Interacts with people | Generates content | Personal data | Automated decisions | Determined by |
| --- | --- | --- | --- | --- | --- | --- |
| **high** | Annex III point 5(b): creditworthiness and credit scoring | False | False | False | False | heuristic |

Keyword detector over the repository documentation and code: Annex III point 5(b): creditworthiness and credit scoring

Evidence:
- `README.md:4` — computes a creditworthiness score with a points-based scorecard (version 3.1) from income, existing debt,

## Summary

| Status | Requirements |
| --- | --- |
| ❌ non-compliant | 0 |
| ⚠️ gap | 1 |
| ❔ insufficient evidence | 2 |
| ✅ compliant | 0 |
| ➖ not applicable | 8 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| Art. 5(1)(c) | Principles relating to processing of personal data | ➖ not applicable | — | applicability |
| Art. 5(1)(e) | Principles relating to processing of personal data | ➖ not applicable | — | applicability |
| Art. 13(1)(c) | Information to be provided where personal data are collected from the data subject | ➖ not applicable | — | applicability |
| Art. 13(2)(a) | Information to be provided where personal data are collected from the data subject | ➖ not applicable | — | applicability |
| Art. 22(1) | Automated individual decision-making, including profiling | ➖ not applicable | — | applicability |
| Art. 22(3) | Automated individual decision-making, including profiling | ➖ not applicable | — | applicability |
| Art. 25(1) | Data protection by design and by default | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| Art. 30(1) | Records of processing activities | ⚠️ gap | missing | rule: yaml.ropa_present |
| Art. 32(1)(a) | Security of processing | ➖ not applicable | — | applicability |
| Art. 32(1)(b) | Security of processing | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| Art. 35(1) | Data protection impact assessment | ➖ not applicable | — | applicability |

## Findings (1)

### ⚠️ gap — Art. 30(1): Records of processing activities

**Requirement:** Each controller shall maintain a record of processing activities under its responsibility.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 30(1)  
**Checked by:** rule: yaml.ropa_present, confidence 1.00  

> Each controller shall maintain a record of processing activities under its responsibility.

**Rationale:** Records of processing activities: none of ['docs/records_of_processing*.md', 'docs/ropa*.md', 'ROPA.md', 'records_of_processing*.yaml'] exists

**Deterministic checks:**
- `yaml.ropa_present` (yaml): fail — Records of processing activities: none of ['docs/records_of_processing*.md', 'docs/ropa*.md', 'ROPA.md', 'records_of_processing*.yaml'] exists

## Human review queue (2)

### ❔ insufficient evidence — Art. 25(1): Data protection by design and by default

**Requirement:** The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 25(1)  
**Checked by:** keyword baseline  
**Human review required.**  

> The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner.

**Rationale:** Keyword baseline: no pattern of nl.pii_minimisation matched.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Data protection by design and by default The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner. log email name phone redact pseudonym hash pii"} → 5 ranked chunks
  - `grep` {"pattern": "log\|email\|name\|phone\|redact\|pseudonym"} → 17 matching lines in 5 files

</details>

### ❔ insufficient evidence — Art. 32(1)(b): Security of processing

**Requirement:** The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (b) the ability to ensure the ongoing confidentiality, integrity, availability and resilience of processing systems and services.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 32(1)(b)  
**Checked by:** keyword baseline  
**Human review required.**  

> The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (b) the ability to ensure the ongoing confidentiality, integrity, availability and resilience of processing systems and services.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

**Deterministic checks:**
- `rego.db_not_public` (rego): inconclusive — Databases are not publicly accessible: no matching resources to check
- `rego.no_open_ingress` (rego): inconclusive — No unrestricted network ingress: no matching resources to check

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Security of processing The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (b) the ability to ensure the ongoing confidentiality, integrity, availability and resilience of processing systems and services. confidentiality organisational availability resilience processing implement"} → 5 ranked chunks
  - `grep` {"pattern": "confidentiality\|organisational\|availability\|resilience\|processing\|implement"} → 0 matching lines in 0 files

</details>

## Compliant requirements (0)

## Not applicable / not assessed (8)

| Requirement | Status | Reason |
| --- | --- | --- |
| Art. 5(1)(c) | ➖ not applicable | Applies only to systems that process personal data; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |
| Art. 5(1)(e) | ➖ not applicable | Applies only to systems that process personal data; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |
| Art. 13(1)(c) | ➖ not applicable | Applies only to systems that process personal data; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |
| Art. 13(2)(a) | ➖ not applicable | Applies only to systems that process personal data; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |
| Art. 22(1) | ➖ not applicable | Applies only to systems that process personal data and systems that take solely automated decisions about people; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |
| Art. 22(3) | ➖ not applicable | Applies only to systems that process personal data and systems that take solely automated decisions about people; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |
| Art. 32(1)(a) | ➖ not applicable | Applies only to systems that process personal data; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |
| Art. 35(1) | ➖ not applicable | Applies only to systems that process personal data; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=False, automated_decisions=False. |

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\gdpr_core.md` sha256 `b0c41a59e6e5e787…`; application fingerprint `bd9c906e92fadfa2…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.2s.

<details><summary>Per-requirement agent trace</summary>

- **Art. 25(1)**: rule_mapper (rules ['nl.pii_minimisation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **Art. 30(1)**: rule_mapper (rules ['yaml.ropa_present'] (heuristic)) → rule_engine (yaml.ropa_present=fail) → citation_verifier (accepted)
- **Art. 32(1)(b)**: rule_mapper (rules ['rego.db_not_public', 'rego.no_open_ingress'] (heuristic)) → rule_engine (rego.db_not_public=inconclusive; rego.no_open_ingress=inconclusive -> judge decides) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 3 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)

</details>
