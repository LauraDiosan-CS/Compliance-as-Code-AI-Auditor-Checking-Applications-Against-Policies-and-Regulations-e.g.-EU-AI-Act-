# Compliance audit — Northwind Bank — Model Risk Management Standard (MRM-2025)

**Application:** `credit_scoring` (19 files) · **Policy:** `northwind_model_risk_standard` (10 clauses) · **Audit:** `30526fa10f99` · **Date:** 2026-11-29T13:43:55+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **1 finding(s)**: 1 non-compliant, 0 gap(s); 0 compliant; 9 need human review; 0 not applicable.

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
| ❌ non-compliant | 1 |
| ⚠️ gap | 0 |
| ❔ insufficient evidence | 9 |
| ✅ compliant | 0 |
| ➖ not applicable | 0 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| MRM-01 | A. Traceability | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-02 | A. Traceability | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-03 | B. Human control | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-04 | B. Human control | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-05 | C. Model documentation | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-06 | C. Model documentation | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-07 | D. Technical safeguards | ❌ non-compliant | `settings/production.toml:7` | rule: yaml.no_hardcoded_secrets |
| MRM-08 | D. Technical safeguards | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-09 | D. Technical safeguards | ❔ insufficient evidence | no verifiable evidence | keyword baseline |
| MRM-10 | D. Technical safeguards | ❔ insufficient evidence | no verifiable evidence | keyword baseline |

## Findings (1)

### ❌ non-compliant — MRM-07: D. Technical safeguards

**Requirement:** Credentials shall not be embedded in the codebase.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-07  
**Checked by:** rule: yaml.no_hardcoded_secrets, confidence 1.00  

> Credentials shall not be embedded in the codebase.

**Rationale:** No hard-coded secrets: 1 forbidden match(es)

**Evidence:**
- `settings/production.toml:7`
  ```
  bureau_api_token = "nwb_9a8b7c6d5e4f3a2b1c0d"
  ```

**Deterministic checks:**
- `yaml.no_hardcoded_secrets` (yaml): fail — No hard-coded secrets: 1 forbidden match(es)

## Human review queue (9)

### ❔ insufficient evidence — MRM-01: A. Traceability

**Requirement:** Each scoring outcome shall leave a durable trace recording when it was produced and by which scorecard release.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-01  
**Checked by:** keyword baseline  
**Human review required.**  

> Each scoring outcome shall leave a durable trace recording when it was produced and by which scorecard release.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "A. Traceability Each scoring outcome shall leave a durable trace recording when it was produced and by which scorecard release. recording scorecard produced scoring outcome durable"} → 5 ranked chunks
  - `grep` {"pattern": "recording\|scorecard\|produced\|scoring\|outcome\|durable"} → 42 matching lines in 14 files

</details>

### ❔ insufficient evidence — MRM-02: A. Traceability

**Requirement:** Decision traces shall be preserved for no less than half a year.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-02  
**Checked by:** keyword baseline  
**Human review required.**  

> Decision traces shall be preserved for no less than half a year.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "A. Traceability Decision traces shall be preserved for no less than half a year. preserved decision traces less half year"} → 5 ranked chunks
  - `grep` {"pattern": "preserved\|decision\|traces\|less\|half\|year"} → 8 matching lines in 5 files

</details>

### ❔ insufficient evidence — MRM-03: B. Human control

**Requirement:** Credit officers shall be able to overturn any automated outcome.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-03  
**Checked by:** keyword baseline  
**Human review required.**  

> Credit officers shall be able to overturn any automated outcome.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "B. Human control Credit officers shall be able to overturn any automated outcome. automated officers overturn outcome credit able"} → 5 ranked chunks
  - `grep` {"pattern": "automated\|officers\|overturn\|outcome\|credit\|able"} → 85 matching lines in 16 files

</details>

### ❔ insufficient evidence — MRM-04: B. Human control

**Requirement:** Operations staff shall be able to suspend automated scoring at short notice, falling back to manual underwriting.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-04  
**Checked by:** keyword baseline  
**Human review required.**  

> Operations staff shall be able to suspend automated scoring at short notice, falling back to manual underwriting.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "B. Human control Operations staff shall be able to suspend automated scoring at short notice, falling back to manual underwriting. underwriting operations automated suspend scoring falling"} → 5 ranked chunks
  - `grep` {"pattern": "underwriting\|operations\|automated\|suspend\|scoring\|falling"} → 19 matching lines in 8 files

</details>

### ❔ insufficient evidence — MRM-05: C. Model documentation

**Requirement:** Model documentation shall describe the release that is currently in production.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-05  
**Checked by:** keyword baseline  
**Human review required.**  

> Model documentation shall describe the release that is currently in production.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "C. Model documentation Model documentation shall describe the release that is currently in production. documentation production currently describe release"} → 5 ranked chunks
  - `grep` {"pattern": "documentation\|production\|currently\|describe\|release"} → 15 matching lines in 9 files

</details>

### ❔ insufficient evidence — MRM-06: C. Model documentation

**Requirement:** Discrimination testing across protected groups shall be performed before each release and its results recorded.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-06  
**Checked by:** keyword baseline  
**Human review required.**  

> Discrimination testing across protected groups shall be performed before each release and its results recorded.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "C. Model documentation Discrimination testing across protected groups shall be performed before each release and its results recorded. discrimination protected performed recorded testing release"} → 5 ranked chunks
  - `grep` {"pattern": "discrimination\|protected\|performed\|recorded\|testing\|release"} → 14 matching lines in 8 files

</details>

### ❔ insufficient evidence — MRM-08: D. Technical safeguards

**Requirement:** Workloads shall not execute with superuser privileges.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-08  
**Checked by:** keyword baseline  
**Human review required.**  

> Workloads shall not execute with superuser privileges.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "D. Technical safeguards Workloads shall not execute with superuser privileges. privileges workloads superuser execute"} → 0 ranked chunks
  - `grep` {"pattern": "privileges\|workloads\|superuser\|execute"} → 0 matching lines in 0 files

</details>

### ❔ insufficient evidence — MRM-09: D. Technical safeguards

**Requirement:** Customer identifiers in operational telemetry shall be pseudonymous.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-09  
**Checked by:** keyword baseline  
**Human review required.**  

> Customer identifiers in operational telemetry shall be pseudonymous.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "D. Technical safeguards Customer identifiers in operational telemetry shall be pseudonymous. pseudonymous identifiers operational telemetry customer"} → 4 ranked chunks
  - `grep` {"pattern": "pseudonymous\|identifiers\|operational\|telemetry\|customer"} → 6 matching lines in 4 files

</details>

### ❔ insufficient evidence — MRM-10: D. Technical safeguards

**Requirement:** Data stores holding customer information shall not accept connections from the open internet.  
**Source:** Northwind Bank — Model Risk Management Standard (MRM-2025), MRM-10  
**Checked by:** keyword baseline  
**Human review required.**  

> Data stores holding customer information shall not accept connections from the open internet.

**Rationale:** No deterministic rule decides this requirement and no LLM is configured: needs a human reviewer.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "D. Technical safeguards Data stores holding customer information shall not accept connections from the open internet. information connections customer internet holding stores"} → 5 ranked chunks
  - `grep` {"pattern": "information\|connections\|customer\|internet\|holding\|stores"} → 2 matching lines in 2 files

</details>

## Compliant requirements (0)

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\northwind_model_risk_standard.md` sha256 `cea039539ef925d8…`; application fingerprint `bd9c906e92fadfa2…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.2s.

<details><summary>Per-requirement agent trace</summary>

- **MRM-01**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-02**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-03**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-04**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-05**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-06**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-07**: rule_mapper (rules ['yaml.no_hardcoded_secrets'] (heuristic)) → rule_engine (yaml.no_hardcoded_secrets=fail) → citation_verifier (accepted)
- **MRM-08**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 0 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-09**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)
- **MRM-10**: rule_mapper (rules [] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 7 evidence items selected) → judge (insufficient_evidence (heuristic)) → citation_verifier (accepted)

</details>
