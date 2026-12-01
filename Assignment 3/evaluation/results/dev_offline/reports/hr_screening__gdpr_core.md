# Compliance audit — GDPR — core obligations for applications that process personal data

**Application:** `hr_screening` (20 files) · **Policy:** `gdpr_core` (11 clauses) · **Audit:** `ee60dee860c0` · **Date:** 2026-11-29T13:43:49+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **9 finding(s)**: 6 non-compliant, 3 gap(s); 2 compliant; 0 need human review; 0 not applicable.

## System profile

| Risk tier | Basis | Interacts with people | Generates content | Personal data | Automated decisions | Determined by |
| --- | --- | --- | --- | --- | --- | --- |
| **high** | Annex III point 4: employment, recruitment and screening of job applications | False | False | True | True | heuristic |

Keyword detector over the repository documentation and code: Annex III point 4: employment, recruitment and screening of job applications

Evidence:
- `README.md:1` — # TalentRank — AI-assisted candidate screening

## Summary

| Status | Requirements |
| --- | --- |
| ❌ non-compliant | 6 |
| ⚠️ gap | 3 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 2 |
| ➖ not applicable | 0 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| Art. 5(1)(c) | Principles relating to processing of personal data | ❌ non-compliant | `src/talentrank/audit_log.py:13` | keyword baseline |
| Art. 5(1)(e) | Principles relating to processing of personal data | ⚠️ gap | `infra/main.tf:23` | rule: rego.data_lifecycle |
| Art. 13(1)(c) | Information to be provided where personal data are collected from the data subject | ✅ compliant | `PRIVACY.md:6` | rule: yaml.privacy_notice_legal_basis |
| Art. 13(2)(a) | Information to be provided where personal data are collected from the data subject | ✅ compliant | `PRIVACY.md:11` | rule: yaml.privacy_notice_retention |
| Art. 22(1) | Automated individual decision-making, including profiling | ❌ non-compliant | `docs/adr/0002-automatic-rejection.md:11` | keyword baseline |
| Art. 22(3) | Automated individual decision-making, including profiling | ❌ non-compliant | `src/talentrank/notifications.py:8` | keyword baseline |
| Art. 25(1) | Data protection by design and by default | ❌ non-compliant | `src/talentrank/audit_log.py:13` | keyword baseline |
| Art. 30(1) | Records of processing activities | ⚠️ gap | missing | rule: yaml.ropa_present |
| Art. 32(1)(a) | Security of processing | ❌ non-compliant | `infra/main.tf:53` | rule: rego.storage_encryption |
| Art. 32(1)(b) | Security of processing | ❌ non-compliant | `infra/main.tf:54`, `infra/main.tf:68` | rule: rego.db_not_public, rego.no_open_ingress |
| Art. 35(1) | Data protection impact assessment | ⚠️ gap | missing | rule: yaml.privacy_notice_legal_basis, yaml.dpia_present |

## Findings (9)

### ❌ non-compliant — Art. 5(1)(c): Principles relating to processing of personal data

**Requirement:** Personal data shall be: (c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed ('data minimisation');  
**Source:** GDPR — core obligations for applications that process personal data, Art. 5(1)(c)  
**Checked by:** keyword baseline, confidence 0.50  

> Personal data shall be: (c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed ('data minimisation');

**Rationale:** Keyword baseline: a violation pattern of nl.pii_minimisation matched.

**Evidence:**
- `src/talentrank/audit_log.py:13`
  ```
  "applicant_email": application["email"],
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Principles relating to processing of personal data Personal data shall be: (c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed ('data minimisation'); log email name phone redact pseudonym hash pii"} → 5 ranked chunks
  - `grep` {"pattern": "log\|email\|name\|phone\|redact\|pseudonym"} → 44 matching lines in 12 files

</details>

### ❌ non-compliant — Art. 22(1): Automated individual decision-making, including profiling

**Requirement:** The data subject shall have the right not to be subject to a decision based solely on automated processing, including profiling, which produces legal effects concerning him or her or similarly significantly affects him or her.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 22(1)  
**Checked by:** keyword baseline, confidence 0.50  

> The data subject shall have the right not to be subject to a decision based solely on automated processing, including profiling, which produces legal effects concerning him or her or similarly significantly affects him or her.

**Rationale:** Keyword baseline: a violation pattern of nl.no_solely_automated_decisions matched.

**Evidence:**
- `docs/adr/0002-automatic-rejection.md:11`
  ```
  Applications scoring below 0.35 are rejected automatically. Rejections are final and are sent to the applicant
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Automated individual decision-making, including profiling The data subject shall have the right not to be subject to a decision based solely on automated processing, including profiling, which produces legal effects concerning him or her or similarly significantly affects him or her. automatically reject decision human review approve final significantly processing"} → 5 ranked chunks
  - `grep` {"pattern": "automatically\|reject\|decision\|human\\ review\|approve\|final"} → 37 matching lines in 12 files

</details>

### ❌ non-compliant — Art. 22(3): Automated individual decision-making, including profiling

**Requirement:** Where automated decision-making is allowed, the data controller shall implement suitable measures to safeguard the data subject's rights and freedoms and legitimate interests, at least the right to obtain human intervention on the part of the controller, to express his or her point of view and to contest the decision.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 22(3)  
**Checked by:** keyword baseline, confidence 0.50  

> Where automated decision-making is allowed, the data controller shall implement suitable measures to safeguard the data subject's rights and freedoms and legitimate interests, at least the right to obtain human intervention on the part of the controller, to express his or her point of view and to contest the decision.

**Rationale:** Keyword baseline: a violation pattern of nl.contest_automated_decisions matched.

**Evidence:**
- `src/talentrank/notifications.py:8`
  ```
  "forward with your application. This decision is final and cannot be appealed.\n\nAcme Recruiting"
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Automated individual decision-making, including profiling Where automated decision-making is allowed, the data controller shall implement suitable measures to safeguard the data subject's rights and freedoms and legitimate interests, at least the right to obtain human intervention on the part of the controller, to express his or her point of view and to contest the decision. appeal contest human review request review final handover decision-making intervention"} → 5 ranked chunks
  - `grep` {"pattern": "appeal\|contest\|human\\ review\|request\\ review\|final\|handover"} → 6 matching lines in 4 files

</details>

### ❌ non-compliant — Art. 25(1): Data protection by design and by default

**Requirement:** The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 25(1)  
**Checked by:** keyword baseline, confidence 0.50  

> The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner.

**Rationale:** Keyword baseline: a violation pattern of nl.pii_minimisation matched.

**Evidence:**
- `src/talentrank/audit_log.py:13`
  ```
  "applicant_email": application["email"],
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Data protection by design and by default The controller shall, both at the time of the determination of the means for processing and at the time of the processing itself, implement appropriate technical and organisational measures, such as pseudonymisation, which are designed to implement data-protection principles, such as data minimisation, in an effective manner. log email name phone redact pseudonym hash pii"} → 5 ranked chunks
  - `grep` {"pattern": "log\|email\|name\|phone\|redact\|pseudonym"} → 44 matching lines in 12 files

</details>

### ❌ non-compliant — Art. 32(1)(a): Security of processing

**Requirement:** The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (a) the pseudonymisation and encryption of personal data;  
**Source:** GDPR — core obligations for applications that process personal data, Art. 32(1)(a)  
**Checked by:** rule: rego.storage_encryption, confidence 1.00  

> The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (a) the pseudonymisation and encryption of personal data;

**Rationale:** aws_db_instance.applicants storage_encrypted = false

**Evidence:**
- `infra/main.tf:53`
  ```
  storage_encrypted           = false
  ```

**Deterministic checks:**
- `rego.storage_encryption` (rego): fail — aws_db_instance.applicants storage_encrypted = false

### ❌ non-compliant — Art. 32(1)(b): Security of processing

**Requirement:** The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (b) the ability to ensure the ongoing confidentiality, integrity, availability and resilience of processing systems and services.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 32(1)(b)  
**Checked by:** rule: rego.db_not_public, rego.no_open_ingress, confidence 1.00  

> The controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (b) the ability to ensure the ongoing confidentiality, integrity, availability and resilience of processing systems and services.

**Rationale:** aws_db_instance.applicants is publicly accessible | aws_security_group.db allows ports 5432-5432 from the whole internet

**Evidence:**
- `infra/main.tf:54`
  ```
  publicly_accessible         = true
  ```
- `infra/main.tf:68`
  ```
  cidr_blocks = ["0.0.0.0/0"]
  ```

**Deterministic checks:**
- `rego.db_not_public` (rego): fail — aws_db_instance.applicants is publicly accessible
- `rego.no_open_ingress` (rego): fail — aws_security_group.db allows ports 5432-5432 from the whole internet

### ⚠️ gap — Art. 5(1)(e): Principles relating to processing of personal data

**Requirement:** Personal data shall be: (e) kept in a form which permits identification of data subjects for no longer than is necessary for the purposes for which the personal data are processed ('storage limitation').  
**Source:** GDPR — core obligations for applications that process personal data, Art. 5(1)(e)  
**Checked by:** rule: rego.data_lifecycle, confidence 1.00  

> Personal data shall be: (e) kept in a form which permits identification of data subjects for no longer than is necessary for the purposes for which the personal data are processed ('storage limitation').

**Rationale:** aws_s3_bucket.cv_uploads holds personal data but has no expiring lifecycle rule

**Evidence:**
- `infra/main.tf:23`
  ```
  data_classification = "personal"
  ```

**Deterministic checks:**
- `rego.data_lifecycle` (rego): fail — aws_s3_bucket.cv_uploads holds personal data but has no expiring lifecycle rule

### ⚠️ gap — Art. 30(1): Records of processing activities

**Requirement:** Each controller shall maintain a record of processing activities under its responsibility.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 30(1)  
**Checked by:** rule: yaml.ropa_present, confidence 1.00  

> Each controller shall maintain a record of processing activities under its responsibility.

**Rationale:** Records of processing activities: none of ['docs/records_of_processing*.md', 'docs/ropa*.md', 'ROPA.md', 'records_of_processing*.yaml'] exists

**Deterministic checks:**
- `yaml.ropa_present` (yaml): fail — Records of processing activities: none of ['docs/records_of_processing*.md', 'docs/ropa*.md', 'ROPA.md', 'records_of_processing*.yaml'] exists

### ⚠️ gap — Art. 35(1): Data protection impact assessment

**Requirement:** Where a type of processing in particular using new technologies, and taking into account the nature, scope, context and purposes of the processing, is likely to result in a high risk to the rights and freedoms of natural persons, the controller shall, prior to the processing, carry out an assessment of the impact of the envisaged processing operations on the protection of personal data.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 35(1)  
**Checked by:** rule: yaml.privacy_notice_legal_basis, yaml.dpia_present, confidence 1.00  

> Where a type of processing in particular using new technologies, and taking into account the nature, scope, context and purposes of the processing, is likely to result in a high risk to the rights and freedoms of natural persons, the controller shall, prior to the processing, carry out an assessment of the impact of the envisaged processing operations on the protection of personal data.

**Rationale:** Data protection impact assessment: none of ['docs/dpia*.md', 'DPIA.md', 'docs/data_protection_impact*.md'] exists

**Deterministic checks:**
- `yaml.privacy_notice_legal_basis` (yaml): pass — Privacy notice states purposes and legal basis: 1 matching line(s)
- `yaml.dpia_present` (yaml): fail — Data protection impact assessment: none of ['docs/dpia*.md', 'DPIA.md', 'docs/data_protection_impact*.md'] exists

## Compliant requirements (2)

### ✅ compliant — Art. 13(1)(c): Information to be provided where personal data are collected from the data subject

**Requirement:** Where personal data relating to a data subject are collected from the data subject, the controller shall, at the time when personal data are obtained, provide the data subject with the following information: (c) the purposes of the processing for which the personal data are intended as well as the legal basis for the processing.  
**Source:** GDPR — core obligations for applications that process personal data, Art. 13(1)(c)  
**Checked by:** rule: yaml.privacy_notice_legal_basis, confidence 1.00  

> Where personal data relating to a data subject are collected from the data subject, the controller shall, at the time when personal data are obtained, provide the data subject with the following information: (c) the purposes of the processing for which the personal data are intended as well as the legal basis for the processing.

**Rationale:** Privacy notice states purposes and legal basis: 1 matching line(s)

**Evidence:**
- `PRIVACY.md:6`
  ```
  Legal basis: steps prior to entering into an employment contract (Art. 6(1)(b) GDPR) and our legitimate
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
- `PRIVACY.md:11`
  ```
  Retention: we keep application data for 6 months after the vacancy is closed, then delete it.
  ```

**Deterministic checks:**
- `yaml.privacy_notice_retention` (yaml): pass — Privacy notice states the retention period: 1 matching line(s)

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\gdpr_core.md` sha256 `b0c41a59e6e5e787…`; application fingerprint `082548c364e1d340…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.2s.

<details><summary>Per-requirement agent trace</summary>

- **Art. 5(1)(c)**: rule_mapper (rules ['nl.pii_minimisation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(e)**: rule_mapper (rules ['rego.data_lifecycle', 'nl.storage_limitation'] (heuristic)) → rule_engine (rego.data_lifecycle=fail) → citation_verifier (accepted)
- **Art. 13(1)(c)**: rule_mapper (rules ['yaml.privacy_notice_legal_basis'] (heuristic)) → rule_engine (yaml.privacy_notice_legal_basis=pass) → citation_verifier (accepted)
- **Art. 13(2)(a)**: rule_mapper (rules ['yaml.privacy_notice_retention'] (heuristic)) → rule_engine (yaml.privacy_notice_retention=pass) → citation_verifier (accepted)
- **Art. 22(1)**: rule_mapper (rules ['nl.no_solely_automated_decisions'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 22(3)**: rule_mapper (rules ['nl.contest_automated_decisions'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 25(1)**: rule_mapper (rules ['nl.pii_minimisation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 30(1)**: rule_mapper (rules ['yaml.ropa_present'] (heuristic)) → rule_engine (yaml.ropa_present=fail) → citation_verifier (accepted)
- **Art. 32(1)(a)**: rule_mapper (rules ['rego.storage_encryption', 'nl.pseudonymisation'] (heuristic)) → rule_engine (rego.storage_encryption=fail) → citation_verifier (accepted)
- **Art. 32(1)(b)**: rule_mapper (rules ['rego.db_not_public', 'rego.no_open_ingress'] (heuristic)) → rule_engine (rego.db_not_public=fail; rego.no_open_ingress=fail) → citation_verifier (accepted)
- **Art. 35(1)**: rule_mapper (rules ['yaml.privacy_notice_legal_basis', 'yaml.dpia_present'] (heuristic)) → rule_engine (yaml.privacy_notice_legal_basis=pass; yaml.dpia_present=fail) → citation_verifier (accepted)

</details>
