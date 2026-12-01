# Compliance audit — Acme Corp — Responsible AI and Engineering Policy (v2.1)

**Application:** `hr_screening` (20 files) · **Policy:** `internal_responsible_ai` (14 clauses) · **Audit:** `01677bd1f731` · **Date:** 2026-11-29T13:43:50+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **8 finding(s)**: 8 non-compliant, 0 gap(s); 4 compliant; 0 need human review; 2 not applicable.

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
| ❌ non-compliant | 8 |
| ⚠️ gap | 0 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 4 |
| ➖ not applicable | 2 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| RAI-01 | 1. Record keeping | ❌ non-compliant | `infra/main.tf:74` | rule: rego.log_retention |
| RAI-02 | 1. Record keeping | ❌ non-compliant | `infra/main.tf:74` | rule: rego.log_retention |
| RAI-03 | 2. Human oversight | ❌ non-compliant | `docs/adr/0002-automatic-rejection.md:11` | keyword baseline |
| RAI-04 | 2. Human oversight | ❌ non-compliant | `docs/architecture.md:17` | keyword baseline |
| RAI-05 | 3. Transparency | ➖ not applicable | — | applicability |
| RAI-06 | 3. Transparency | ➖ not applicable | — | applicability |
| RAI-07 | 4. Documentation | ✅ compliant | `MODEL_CARD.md:7`, `MODEL_CARD.md:24`, `MODEL_CARD.md:12` +1 | rule: yaml.model_card_present |
| RAI-08 | 4. Documentation | ❌ non-compliant | `MODEL_CARD.md:3`, `config/model.yaml:3` | rule: yaml.model_card_present, yaml.model_card_current |
| RAI-09 | 4. Documentation | ✅ compliant | `docs/datasheet.md:8`, `docs/datasheet.md:13` | rule: yaml.datasheet_present |
| RAI-10 | 5. Security and privacy | ❌ non-compliant | `config/settings.py:6` | rule: yaml.no_hardcoded_secrets |
| RAI-11 | 5. Security and privacy | ✅ compliant | `Dockerfile:8`, `k8s/deployment.yaml:17` | rule: rego.docker_non_root, rego.k8s_non_root |
| RAI-12 | 5. Security and privacy | ❌ non-compliant | `infra/main.tf:53` | rule: rego.storage_encryption |
| RAI-13 | 5. Security and privacy | ✅ compliant | `docs/architecture.md:6` | keyword baseline |
| RAI-14 | 5. Security and privacy | ❌ non-compliant | `infra/main.tf:54`, `infra/main.tf:68` | rule: rego.db_not_public, rego.no_open_ingress |

## Findings (8)

### ❌ non-compliant — RAI-01: 1. Record keeping

**Requirement:** Every automated decision made by an AI model must be written to an audit log that records the timestamp, the model version and the decision.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-01  
**Checked by:** rule: rego.log_retention, confidence 1.00  

> Every automated decision made by an AI model must be written to an audit log that records the timestamp, the model version and the decision.

**Rationale:** aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

**Evidence:**
- `infra/main.tf:74`
  ```
  retention_in_days = 30
  ```

**Deterministic checks:**
- `rego.log_retention` (rego): fail — aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

### ❌ non-compliant — RAI-02: 1. Record keeping

**Requirement:** Audit logs must be retained for at least 180 days.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-02  
**Checked by:** rule: rego.log_retention, confidence 1.00  

> Audit logs must be retained for at least 180 days.

**Rationale:** aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

**Evidence:**
- `infra/main.tf:74`
  ```
  retention_in_days = 30
  ```

**Deterministic checks:**
- `rego.log_retention` (rego): fail — aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

### ❌ non-compliant — RAI-03: 2. Human oversight

**Requirement:** A designated human reviewer must be able to override or reverse any individual automated decision made by an AI model.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-03  
**Checked by:** keyword baseline, confidence 0.50  

> A designated human reviewer must be able to override or reverse any individual automated decision made by an AI model.

**Rationale:** Keyword baseline: a violation pattern of nl.human_override matched.

**Evidence:**
- `docs/adr/0002-automatic-rejection.md:11`
  ```
  Applications scoring below 0.35 are rejected automatically. Rejections are final and are sent to the applicant
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "2. Human oversight A designated human reviewer must be able to override or reverse any individual automated decision made by an AI model. override review reverse appeal manual review human review final handover"} → 5 ranked chunks
  - `grep` {"pattern": "override\|review\|reverse\|appeal\|manual\\ review\|human\\ review"} → 6 matching lines in 4 files

</details>

### ❌ non-compliant — RAI-04: 2. Human oversight

**Requirement:** Every production AI service must have a kill switch (feature flag or configuration setting) that disables automated decisions or AI answers without a redeploy.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-04  
**Checked by:** keyword baseline, confidence 0.50  

> Every production AI service must have a kill switch (feature flag or configuration setting) that disables automated decisions or AI answers without a redeploy.

**Rationale:** Keyword baseline: a violation pattern of nl.stop_mechanism matched.

**Evidence:**
- `docs/architecture.md:17`
  ```
  Automated screening runs continuously. There is no manual switch to pause automated screening; disabling it
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "2. Human oversight Every production AI service must have a kill switch (feature flag or configuration setting) that disables automated decisions or AI answers without a redeploy. kill switch feature flag enabled disable pause stop halt redeploy"} → 5 ranked chunks
  - `grep` {"pattern": "kill\\ switch\|feature\\ flag\|enabled\|disable\|pause\|stop"} → 1 matching lines in 1 files

</details>

### ❌ non-compliant — RAI-08: 4. Documentation

**Requirement:** The model card must match the model version deployed in production.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-08  
**Checked by:** rule: yaml.model_card_present, yaml.model_card_current, confidence 1.00  

> The model card must match the model version deployed in production.

**Rationale:** Model card matches the deployed model version: MODEL_CARD.md says '1.2.0' but config/model.yaml says '2.0.0'

**Evidence:**
- `MODEL_CARD.md:3`
  ```
  Model version: 1.2.0
  ```
- `config/model.yaml:3`
  ```
  version: 2.0.0
  ```

**Deterministic checks:**
- `yaml.model_card_present` (yaml): pass — Model card with the required sections: MODEL_CARD.md has all required sections
- `yaml.model_card_current` (yaml): fail — Model card matches the deployed model version: MODEL_CARD.md says '1.2.0' but config/model.yaml says '2.0.0'

### ❌ non-compliant — RAI-10: 5. Security and privacy

**Requirement:** Secrets (API keys, passwords, tokens) must never be hard-coded in source code or configuration; they must come from a secret store or from environment variables.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-10  
**Checked by:** rule: yaml.no_hardcoded_secrets, confidence 1.00  

> Secrets (API keys, passwords, tokens) must never be hard-coded in source code or configuration; they must come from a secret store or from environment variables.

**Rationale:** No hard-coded secrets: 1 forbidden match(es)

**Evidence:**
- `config/settings.py:6`
  ```
  EMAIL_API_KEY = "tr_live_9f8e7d6c5b4a39281706"
  ```

**Deterministic checks:**
- `yaml.no_hardcoded_secrets` (yaml): fail — No hard-coded secrets: 1 forbidden match(es)

### ❌ non-compliant — RAI-12: 5. Security and privacy

**Requirement:** Storage holding personal data must be encrypted at rest.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-12  
**Checked by:** rule: rego.storage_encryption, confidence 1.00  

> Storage holding personal data must be encrypted at rest.

**Rationale:** aws_db_instance.applicants storage_encrypted = false

**Evidence:**
- `infra/main.tf:53`
  ```
  storage_encrypted           = false
  ```

**Deterministic checks:**
- `rego.storage_encryption` (rego): fail — aws_db_instance.applicants storage_encrypted = false

### ❌ non-compliant — RAI-14: 5. Security and privacy

**Requirement:** Databases must not be reachable from the public internet.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-14  
**Checked by:** rule: rego.db_not_public, rego.no_open_ingress, confidence 1.00  

> Databases must not be reachable from the public internet.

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

## Compliant requirements (4)

### ✅ compliant — RAI-07: 4. Documentation

**Requirement:** Each model must have a model card with the sections Intended use, Limitations, Training data and Performance.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-07  
**Checked by:** rule: yaml.model_card_present, confidence 1.00  

> Each model must have a model card with the sections Intended use, Limitations, Training data and Performance.

**Rationale:** Model card with the required sections: MODEL_CARD.md has all required sections

**Evidence:**
- `MODEL_CARD.md:7`
  ```
  ## Intended use
  ```
- `MODEL_CARD.md:24`
  ```
  ## Limitations
  ```
- `MODEL_CARD.md:12`
  ```
  ## Training data
  ```
- `MODEL_CARD.md:16`
  ```
  ## Performance
  ```

**Deterministic checks:**
- `yaml.model_card_present` (yaml): pass — Model card with the required sections: MODEL_CARD.md has all required sections

### ✅ compliant — RAI-09: 4. Documentation

**Requirement:** Every dataset used to train or ground a model must be described by a datasheet that documents its origin, its collection process and its known biases.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-09  
**Checked by:** rule: yaml.datasheet_present, confidence 1.00  

> Every dataset used to train or ground a model must be described by a datasheet that documents its origin, its collection process and its known biases.

**Rationale:** Datasheet for the training data: docs/datasheet.md has all required sections

**Evidence:**
- `docs/datasheet.md:8`
  ```
  ## Composition
  ```
- `docs/datasheet.md:13`
  ```
  ## Collection process
  ```

**Deterministic checks:**
- `yaml.datasheet_present` (yaml): pass — Datasheet for the training data: docs/datasheet.md has all required sections

### ✅ compliant — RAI-11: 5. Security and privacy

**Requirement:** Containers must not run as root.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-11  
**Checked by:** rule: rego.docker_non_root, rego.k8s_non_root, confidence 1.00  

> Containers must not run as root.

**Rationale:** Dockerfile runs as USER app | Deployment/talentrank-api container api runs as non-root

**Evidence:**
- `Dockerfile:8`
  ```
  USER app
  ```
- `k8s/deployment.yaml:17`
  ```
  runAsNonRoot: true
  ```

**Deterministic checks:**
- `rego.docker_non_root` (rego): pass — Dockerfile runs as USER app
- `rego.k8s_non_root` (rego): pass — Deployment/talentrank-api container api runs as non-root

### ✅ compliant — RAI-13: 5. Security and privacy

**Requirement:** Personal data (names, e-mail addresses, phone numbers) must not be written to application logs in clear text.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-13  
**Checked by:** keyword baseline, confidence 0.50  

> Personal data (names, e-mail addresses, phone numbers) must not be written to application logs in clear text.

**Rationale:** Keyword baseline: a compliance pattern of nl.pii_minimisation matched.

**Evidence:**
- `docs/architecture.md:6`
  ```
  2. `scoring.py` pseudonymises the application, extracts features and scores it with the ranker.
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "5. Security and privacy Personal data (names, e-mail addresses, phone numbers) must not be written to application logs in clear text. log email name phone redact pseudonym hash pii"} → 5 ranked chunks
  - `grep` {"pattern": "log\|email\|name\|phone\|redact\|pseudonym"} → 44 matching lines in 12 files

</details>

## Not applicable / not assessed (2)

| Requirement | Status | Reason |
| --- | --- | --- |
| RAI-05 | ➖ not applicable | Applies only to systems that interact directly with people; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=True, automated_decisions=True. |
| RAI-06 | ➖ not applicable | Applies only to systems that generate synthetic content; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=True, automated_decisions=True. |

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\internal_responsible_ai.md` sha256 `b7e3c5e9b3a4a263…`; application fingerprint `082548c364e1d340…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.3s.

<details><summary>Per-requirement agent trace</summary>

- **RAI-01**: rule_mapper (rules ['rego.log_retention', 'nl.decision_logging'] (heuristic)) → rule_engine (rego.log_retention=fail) → citation_verifier (accepted)
- **RAI-02**: rule_mapper (rules ['rego.log_retention', 'nl.decision_logging'] (heuristic)) → rule_engine (rego.log_retention=fail) → citation_verifier (accepted)
- **RAI-03**: rule_mapper (rules ['nl.human_override'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **RAI-04**: rule_mapper (rules ['nl.stop_mechanism'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 6 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **RAI-07**: rule_mapper (rules ['yaml.model_card_present'] (heuristic)) → rule_engine (yaml.model_card_present=pass) → citation_verifier (accepted)
- **RAI-08**: rule_mapper (rules ['yaml.model_card_present', 'yaml.model_card_current'] (heuristic)) → rule_engine (yaml.model_card_present=pass; yaml.model_card_current=fail) → citation_verifier (accepted)
- **RAI-09**: rule_mapper (rules ['yaml.datasheet_present', 'nl.data_origin'] (heuristic)) → rule_engine (yaml.datasheet_present=pass) → citation_verifier (accepted)
- **RAI-10**: rule_mapper (rules ['yaml.no_hardcoded_secrets'] (heuristic)) → rule_engine (yaml.no_hardcoded_secrets=fail) → citation_verifier (accepted)
- **RAI-11**: rule_mapper (rules ['rego.docker_non_root', 'rego.k8s_non_root'] (heuristic)) → rule_engine (rego.docker_non_root=pass; rego.k8s_non_root=pass) → citation_verifier (accepted)
- **RAI-12**: rule_mapper (rules ['rego.storage_encryption'] (heuristic)) → rule_engine (rego.storage_encryption=fail) → citation_verifier (accepted)
- **RAI-13**: rule_mapper (rules ['nl.pii_minimisation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **RAI-14**: rule_mapper (rules ['rego.db_not_public', 'rego.no_open_ingress'] (heuristic)) → rule_engine (rego.db_not_public=fail; rego.no_open_ingress=fail) → citation_verifier (accepted)

</details>
