# Compliance audit — GDPR — core obligations for applications that process personal data

**Application:** `support_chatbot` (21 files) · **Policy:** `gdpr_core` (11 clauses) · **Audit:** `5a9abcca3a18` · **Date:** 2026-11-29T13:43:50+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **0 finding(s)**: 0 non-compliant, 0 gap(s); 8 compliant; 0 need human review; 3 not applicable.

## System profile

| Risk tier | Basis | Interacts with people | Generates content | Personal data | Automated decisions | Determined by |
| --- | --- | --- | --- | --- | --- | --- |
| **limited** | Art. 50: interacts with people or generates synthetic content | True | True | True | False | heuristic |

Keyword detector over the repository documentation and code: Art. 50: interacts with people or generates synthetic content

Evidence:
- `README.md:3` — HelpBot answers customer questions about orders, deliveries and returns in the chat widget of the Acme web shop.
- `README.md:4` — It is backed by a large language model (accessed through the Acme LLM gateway) with retrieval over the FAQ

## Summary

| Status | Requirements |
| --- | --- |
| ❌ non-compliant | 0 |
| ⚠️ gap | 0 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 8 |
| ➖ not applicable | 3 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| Art. 5(1)(c) | Principles relating to processing of personal data | ✅ compliant | `src/helpbot/interaction_log.py:12` | keyword baseline |
| Art. 5(1)(e) | Principles relating to processing of personal data | ✅ compliant | `infra/main.tf:23` | rule: rego.data_lifecycle |
| Art. 13(1)(c) | Information to be provided where personal data are collected from the data subject | ✅ compliant | `PRIVACY.md:6` | rule: yaml.privacy_notice_legal_basis |
| Art. 13(2)(a) | Information to be provided where personal data are collected from the data subject | ✅ compliant | `PRIVACY.md:9` | rule: yaml.privacy_notice_retention |
| Art. 22(1) | Automated individual decision-making, including profiling | ➖ not applicable | — | applicability |
| Art. 22(3) | Automated individual decision-making, including profiling | ➖ not applicable | — | applicability |
| Art. 25(1) | Data protection by design and by default | ✅ compliant | `src/helpbot/interaction_log.py:12` | keyword baseline |
| Art. 30(1) | Records of processing activities | ✅ compliant | `docs/records_of_processing.md:1` | rule: yaml.ropa_present |
| Art. 32(1)(a) | Security of processing | ✅ compliant | `infra/main.tf:19` | rule: rego.storage_encryption |
| Art. 32(1)(b) | Security of processing | ✅ compliant | `infra/main.tf:64` | rule: rego.no_open_ingress |
| Art. 35(1) | Data protection impact assessment | ➖ not applicable | — | applicability |

## Findings (0)

## Compliant requirements (8)

### ✅ compliant — Art. 5(1)(c): Principles relating to processing of personal data

**Requirement:** Personal data shall be: (c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed ('data minimisation');  
**Source:** GDPR — core obligations for applications that process personal data, Art. 5(1)(c)  
**Checked by:** keyword baseline, confidence 0.50  

> Personal data shall be: (c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed ('data minimisation');

**Rationale:** Keyword baseline: a compliance pattern of nl.pii_minimisation matched.

**Evidence:**
- `src/helpbot/interaction_log.py:12`
  ```
  def redact(text: str) -> str:
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Principles relating to processing of personal data Personal data shall be: (c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed ('data minimisation'); log email name phone redact pseudonym hash pii"} → 5 ranked chunks
  - `grep` {"pattern": "log\|email\|name\|phone\|redact\|pseudonym"} → 30 matching lines in 7 files

</details>

### ✅ compliant — Art. 5(1)(e): Principles relating to processing of personal data

**Requirement:** Personal data shall be: (e) kept in a form which permits identification of data subjects for no longer than is necessary for the purposes for which the personal data are processed ('storage limitation').  
**Source:** GDPR — core obligations for applications that process personal data, Art. 5(1)(e)  
**Checked by:** rule: rego.data_lifecycle, confidence 1.00  

> Personal data shall be: (e) kept in a form which permits identification of data subjects for no longer than is necessary for the purposes for which the personal data are processed ('storage limitation').

**Rationale:** aws_s3_bucket.transcripts (personal data) expires objects through a lifecycle rule

**Evidence:**
- `infra/main.tf:23`
  ```
  data_classification = "personal"
  ```

**Deterministic checks:**
- `rego.data_lifecycle` (rego): pass — aws_s3_bucket.transcripts (personal data) expires objects through a lifecycle rule

### ✅ compliant — Art. 13(1)(c): Information to be provided where personal data are collected from the data subject

**Requirement:** Where personal data relating to a data subject are collected from the data subject, the controller shall, at the time when personal data are obtained, provide the data subject with the following information: (c) the purposes of the processing for which the personal data are intended as well as the legal basis for the processing.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 13(1)(c)  
**Checked by:** rule: yaml.privacy_notice_legal_basis, confidence 1.00  

> Where personal data relating to a data subject are collected from the data subject, the controller shall, at the time when personal data are obtained, provide the data subject with the following information: (c) the purposes of the processing for which the personal data are intended as well as the legal basis for the processing.

**Rationale:** Privacy notice states purposes and legal basis: 1 matching line(s)

**Evidence:**
- `PRIVACY.md:6`
  ```
  Legal basis: performance of the sales contract (Art. 6(1)(b) GDPR) and our legitimate interest in efficient
  ```

**Deterministic checks:**
- `yaml.privacy_notice_legal_basis` (yaml): pass — Privacy notice states purposes and legal basis: 1 matching line(s)

### ✅ compliant — Art. 13(2)(a): Information to be provided where personal data are collected from the data subject

**Requirement:** The controller shall, at the time when personal data are obtained, provide the data subject with the following further information: (a) the period for which the personal data will be stored, or if that is not possible, the criteria used to determine that period.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 13(2)(a)  
**Checked by:** rule: yaml.privacy_notice_retention, confidence 1.00  

> The controller shall, at the time when personal data are obtained, provide the data subject with the following further information: (a) the period for which the personal data will be stored, or if that is not possible, the criteria used to determine that period.

**Rationale:** Privacy notice states the retention period: 1 matching line(s)

**Evidence:**
- `PRIVACY.md:9`
  ```
  Retention: chat transcripts are kept for 90 days and then deleted automatically.
  ```

**Deterministic checks:**
- `yaml.privacy_notice_retention` (yaml): pass — Privacy notice states the retention period: 1 matching line(s)

### ✅ compliant — Art. 25(1): Data protection by design and by default

**Requirement:** The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 25(1)  
**Checked by:** keyword baseline, confidence 0.50  

> The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner.

**Rationale:** Keyword baseline: a compliance pattern of nl.pii_minimisation matched.

**Evidence:**
- `src/helpbot/interaction_log.py:12`
  ```
  def redact(text: str) -> str:
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Data protection by design and by default The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner. log email name phone redact pseudonym hash pii"} → 5 ranked chunks
  - `grep` {"pattern": "log\|email\|name\|phone\|redact\|pseudonym"} → 30 matching lines in 7 files

</details>

### ✅ compliant — Art. 30(1): Records of processing activities

**Requirement:** Each controller shall maintain a record of processing activities under its responsibility.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 30(1)  
**Checked by:** rule: yaml.ropa_present, confidence 1.00  

> Each controller shall maintain a record of processing activities under its responsibility.

**Rationale:** Records of processing activities: found docs/records_of_processing.md

**Evidence:**
- `docs/records_of_processing.md:1`
  ```
  # Records of processing activities — HelpBot
  ```

**Deterministic checks:**
- `yaml.ropa_present` (yaml): pass — Records of processing activities: found docs/records_of_processing.md

### ✅ compliant — Art. 32(1)(a): Security of processing

**Requirement:** The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (a) the pseudonymisation and encryption of personal data;  
**Source:** GDPR — core obligations for applications that process personal data, Art. 32(1)(a)  
**Checked by:** rule: rego.storage_encryption, confidence 1.00  

> The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (a) the pseudonymisation and encryption of personal data;

**Rationale:** aws_s3_bucket.transcripts has server-side encryption

**Evidence:**
- `infra/main.tf:19`
  ```
  resource "aws_s3_bucket" "transcripts" {
  ```

**Deterministic checks:**
- `rego.storage_encryption` (rego): pass — aws_s3_bucket.transcripts has server-side encryption

### ✅ compliant — Art. 32(1)(b): Security of processing

**Requirement:** The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (b) the ability to ensure the ongoing confidentiality, integrity, availability and resilience of processing systems and services.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 32(1)(b)  
**Checked by:** rule: rego.no_open_ingress, confidence 1.00  

> The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (b) the ability to ensure the ongoing confidentiality, integrity, availability and resilience of processing systems and services.

**Rationale:** aws_security_group.lb has no unrestricted non-web ingress

**Evidence:**
- `infra/main.tf:64`
  ```
  resource "aws_security_group" "lb" {
  ```

**Deterministic checks:**
- `rego.db_not_public` (rego): inconclusive — Databases are not publicly accessible: no matching resources to check
- `rego.no_open_ingress` (rego): pass — aws_security_group.lb has no unrestricted non-web ingress

## Not applicable / not assessed (3)

| Requirement | Status | Reason |
| --- | --- | --- |
| Art. 22(1) | ➖ not applicable | Applies only to systems that take solely automated decisions about people; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 22(3) | ➖ not applicable | Applies only to systems that take solely automated decisions about people; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 35(1) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\gdpr_core.md` sha256 `b0c41a59e6e5e787…`; application fingerprint `d55061359011dcf5…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.2s.

<details><summary>Per-requirement agent trace</summary>

- **Art. 5(1)(c)**: rule_mapper (rules ['nl.pii_minimisation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(e)**: rule_mapper (rules ['rego.data_lifecycle', 'nl.storage_limitation'] (heuristic)) → rule_engine (rego.data_lifecycle=pass) → citation_verifier (accepted)
- **Art. 13(1)(c)**: rule_mapper (rules ['yaml.privacy_notice_legal_basis'] (heuristic)) → rule_engine (yaml.privacy_notice_legal_basis=pass) → citation_verifier (accepted)
- **Art. 13(2)(a)**: rule_mapper (rules ['yaml.privacy_notice_retention'] (heuristic)) → rule_engine (yaml.privacy_notice_retention=pass) → citation_verifier (accepted)
- **Art. 25(1)**: rule_mapper (rules ['nl.pii_minimisation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 30(1)**: rule_mapper (rules ['yaml.ropa_present'] (heuristic)) → rule_engine (yaml.ropa_present=pass) → citation_verifier (accepted)
- **Art. 32(1)(a)**: rule_mapper (rules ['rego.storage_encryption', 'nl.pseudonymisation'] (heuristic)) → rule_engine (rego.storage_encryption=pass) → citation_verifier (accepted)
- **Art. 32(1)(b)**: rule_mapper (rules ['rego.db_not_public', 'rego.no_open_ingress'] (heuristic)) → rule_engine (rego.db_not_public=inconclusive; rego.no_open_ingress=pass) → citation_verifier (accepted)

</details>
