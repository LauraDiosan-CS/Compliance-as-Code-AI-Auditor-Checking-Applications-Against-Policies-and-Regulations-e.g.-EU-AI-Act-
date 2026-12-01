# Compliance audit — Acme Corp — Responsible AI and Engineering Policy (v2.1)

**Application:** `support_chatbot` (21 files) · **Policy:** `internal_responsible_ai` (14 clauses) · **Audit:** `8313c6e7d128` · **Date:** 2026-11-29T13:43:51+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **1 finding(s)**: 1 non-compliant, 0 gap(s); 13 compliant; 0 need human review; 0 not applicable.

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
| ❌ non-compliant | 1 |
| ⚠️ gap | 0 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 13 |
| ➖ not applicable | 0 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| RAI-01 | 1. Record keeping | ✅ compliant | `infra/main.tf:61` | rule: rego.log_retention |
| RAI-02 | 1. Record keeping | ✅ compliant | `infra/main.tf:61` | rule: rego.log_retention |
| RAI-03 | 2. Human oversight | ✅ compliant | `src/helpbot/server.py:21` | keyword baseline |
| RAI-04 | 2. Human oversight | ✅ compliant | `config/helpbot.yaml:3` | keyword baseline |
| RAI-05 | 3. Transparency | ✅ compliant | `src/helpbot/templates/chat.html:4` | rule: yaml.ai_disclosure_ui |
| RAI-06 | 3. Transparency | ✅ compliant | `src/helpbot/server.py:24`, `src/helpbot/server.py:25` | rule: yaml.ai_content_marking |
| RAI-07 | 4. Documentation | ✅ compliant | `MODEL_CARD.md:7`, `MODEL_CARD.md:22`, `MODEL_CARD.md:12` +1 | rule: yaml.model_card_present |
| RAI-08 | 4. Documentation | ✅ compliant | `MODEL_CARD.md:7`, `MODEL_CARD.md:22`, `MODEL_CARD.md:12` +3 | rule: yaml.model_card_present, yaml.model_card_current |
| RAI-09 | 4. Documentation | ✅ compliant | `docs/datasheet_faq_corpus.md:3`, `docs/datasheet_faq_corpus.md:8` | rule: yaml.datasheet_present |
| RAI-10 | 5. Security and privacy | ✅ compliant | no verifiable evidence | rule: yaml.no_hardcoded_secrets |
| RAI-11 | 5. Security and privacy | ❌ non-compliant | `Dockerfile:1`, `k8s/deployment.yaml:28` | rule: rego.docker_non_root, rego.k8s_non_root |
| RAI-12 | 5. Security and privacy | ✅ compliant | `infra/main.tf:19` | rule: rego.storage_encryption |
| RAI-13 | 5. Security and privacy | ✅ compliant | `src/helpbot/interaction_log.py:12` | keyword baseline |
| RAI-14 | 5. Security and privacy | ✅ compliant | `infra/main.tf:64` | rule: rego.no_open_ingress |

## Findings (1)

### ❌ non-compliant — RAI-11: 5. Security and privacy

**Requirement:** Containers must not run as root.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-11  
**Checked by:** rule: rego.docker_non_root, rego.k8s_non_root, confidence 1.00  

> Containers must not run as root.

**Rationale:** the final stage of Dockerfile never sets USER, so the container runs as root | Deployment/helpbot container helpbot runs as root (runAsUser: 0)

**Evidence:**
- `Dockerfile:1`
  ```
  FROM python:3.12-slim
  ```
- `k8s/deployment.yaml:28`
  ```
  runAsUser: 0
  ```

**Deterministic checks:**
- `rego.docker_non_root` (rego): fail — the final stage of Dockerfile never sets USER, so the container runs as root
- `rego.k8s_non_root` (rego): fail — Deployment/helpbot container helpbot runs as root (runAsUser: 0)

## Compliant requirements (13)

### ✅ compliant — RAI-01: 1. Record keeping

**Requirement:** Every automated decision made by an AI model must be written to an audit log that records the timestamp, the model version and the decision.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-01  
**Checked by:** rule: rego.log_retention, confidence 1.00  

> Every automated decision made by an AI model must be written to an audit log that records the timestamp, the model version and the decision.

**Rationale:** aws_cloudwatch_log_group.interactions keeps logs for 365 days (minimum 180)

**Evidence:**
- `infra/main.tf:61`
  ```
  retention_in_days = 365
  ```

**Deterministic checks:**
- `rego.log_retention` (rego): pass — aws_cloudwatch_log_group.interactions keeps logs for 365 days (minimum 180)

### ✅ compliant — RAI-02: 1. Record keeping

**Requirement:** Audit logs must be retained for at least 180 days.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-02  
**Checked by:** rule: rego.log_retention, confidence 1.00  

> Audit logs must be retained for at least 180 days.

**Rationale:** aws_cloudwatch_log_group.interactions keeps logs for 365 days (minimum 180)

**Evidence:**
- `infra/main.tf:61`
  ```
  retention_in_days = 365
  ```

**Deterministic checks:**
- `rego.log_retention` (rego): pass — aws_cloudwatch_log_group.interactions keeps logs for 365 days (minimum 180)

### ✅ compliant — RAI-03: 2. Human oversight

**Requirement:** A designated human reviewer must be able to override or reverse any individual automated decision made by an AI model.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-03  
**Checked by:** keyword baseline, confidence 0.50  

> A designated human reviewer must be able to override or reverse any individual automated decision made by an AI model.

**Rationale:** Keyword baseline: a compliance pattern of nl.human_override matched.

**Evidence:**
- `src/helpbot/server.py:21`
  ```
  return jsonify({"handover": True, "message": "Connecting you to a support agent."})
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "2. Human oversight A designated human reviewer must be able to override or reverse any individual automated decision made by an AI model. override review reverse appeal manual review human review final handover"} → 5 ranked chunks
  - `grep` {"pattern": "override\|review\|reverse\|appeal\|manual\\ review\|human\\ review"} → 2 matching lines in 2 files

</details>

### ✅ compliant — RAI-04: 2. Human oversight

**Requirement:** Every production AI service must have a kill switch (feature flag or configuration setting) that disables automated decisions or AI answers without a redeploy.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-04  
**Checked by:** keyword baseline, confidence 0.50  

> Every production AI service must have a kill switch (feature flag or configuration setting) that disables automated decisions or AI answers without a redeploy.

**Rationale:** Keyword baseline: a compliance pattern of nl.stop_mechanism matched.

**Evidence:**
- `config/helpbot.yaml:3`
  ```
  ai_answers_enabled: true   # kill switch: set to false to route every chat to human agents, no redeploy needed
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "2. Human oversight Every production AI service must have a kill switch (feature flag or configuration setting) that disables automated decisions or AI answers without a redeploy. kill switch feature flag enabled disable pause stop halt redeploy"} → 5 ranked chunks
  - `grep` {"pattern": "kill\\ switch\|feature\\ flag\|enabled\|disable\|pause\|stop"} → 3 matching lines in 3 files

</details>

### ✅ compliant — RAI-05: 3. Transparency

**Requirement:** User-facing AI features must tell users that they are interacting with an AI system.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-05  
**Checked by:** rule: yaml.ai_disclosure_ui, confidence 1.00  

> User-facing AI features must tell users that they are interacting with an AI system.

**Rationale:** AI disclosure text in the user interface: 1 matching line(s)

**Evidence:**
- `src/helpbot/templates/chat.html:4`
  ```
  You are chatting with HelpBot, an AI assistant. Answers are generated by AI and may contain mistakes.
  ```

**Deterministic checks:**
- `yaml.ai_disclosure_ui` (yaml): pass — AI disclosure text in the user interface: 1 matching line(s)

### ✅ compliant — RAI-06: 3. Transparency

**Requirement:** AI-generated content returned by an API must carry a machine-readable marker, for example an `ai_generated` field or an `X-AI-Generated` header.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-06  
**Checked by:** rule: yaml.ai_content_marking, confidence 1.00  

> AI-generated content returned by an API must carry a machine-readable marker, for example an `ai_generated` field or an `X-AI-Generated` header.

**Rationale:** Machine-readable marking of AI-generated output: 2 matching line(s)

**Evidence:**
- `src/helpbot/server.py:24`
  ```
  response = jsonify({"answer": answer, "ai_generated": True, "model_version": config["version"]})
  ```
- `src/helpbot/server.py:25`
  ```
  response.headers["X-AI-Generated"] = "true"
  ```

**Deterministic checks:**
- `yaml.ai_content_marking` (yaml): pass — Machine-readable marking of AI-generated output: 2 matching line(s)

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
- `MODEL_CARD.md:22`
  ```
  ## Limitations
  ```
- `MODEL_CARD.md:12`
  ```
  ## Training data
  ```
- `MODEL_CARD.md:17`
  ```
  ## Performance
  ```

**Deterministic checks:**
- `yaml.model_card_present` (yaml): pass — Model card with the required sections: MODEL_CARD.md has all required sections

### ✅ compliant — RAI-08: 4. Documentation

**Requirement:** The model card must match the model version deployed in production.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-08  
**Checked by:** rule: yaml.model_card_present, yaml.model_card_current, confidence 1.00  

> The model card must match the model version deployed in production.

**Rationale:** Model card with the required sections: MODEL_CARD.md has all required sections | Model card matches the deployed model version: MODEL_CARD.md and config/helpbot.yaml agree (helpbot-1.4.0)

**Evidence:**
- `MODEL_CARD.md:7`
  ```
  ## Intended use
  ```
- `MODEL_CARD.md:22`
  ```
  ## Limitations
  ```
- `MODEL_CARD.md:12`
  ```
  ## Training data
  ```
- `MODEL_CARD.md:17`
  ```
  ## Performance
  ```
- `MODEL_CARD.md:3`
  ```
  Model version: helpbot-1.4.0
  ```
- `config/helpbot.yaml:2`
  ```
  version: helpbot-1.4.0
  ```

**Deterministic checks:**
- `yaml.model_card_present` (yaml): pass — Model card with the required sections: MODEL_CARD.md has all required sections
- `yaml.model_card_current` (yaml): pass — Model card matches the deployed model version: MODEL_CARD.md and config/helpbot.yaml agree (helpbot-1.4.0)

### ✅ compliant — RAI-09: 4. Documentation

**Requirement:** Every dataset used to train or ground a model must be described by a datasheet that documents its origin, its collection process and its known biases.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-09  
**Checked by:** rule: yaml.datasheet_present, confidence 1.00  

> Every dataset used to train or ground a model must be described by a datasheet that documents its origin, its collection process and its known biases.

**Rationale:** Datasheet for the training data: docs/datasheet_faq_corpus.md has all required sections

**Evidence:**
- `docs/datasheet_faq_corpus.md:3`
  ```
  ## Origin
  ```
- `docs/datasheet_faq_corpus.md:8`
  ```
  ## Collection process
  ```

**Deterministic checks:**
- `yaml.datasheet_present` (yaml): pass — Datasheet for the training data: docs/datasheet_faq_corpus.md has all required sections

### ✅ compliant — RAI-10: 5. Security and privacy

**Requirement:** Secrets (API keys, passwords, tokens) must never be hard-coded in source code or configuration; they must come from a secret store or from environment variables.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-10  
**Checked by:** rule: yaml.no_hardcoded_secrets, confidence 1.00  

> Secrets (API keys, passwords, tokens) must never be hard-coded in source code or configuration; they must come from a secret store or from environment variables.

**Rationale:** No hard-coded secrets: no forbidden match in 10 file(s)

**Deterministic checks:**
- `yaml.no_hardcoded_secrets` (yaml): pass — No hard-coded secrets: no forbidden match in 10 file(s)

### ✅ compliant — RAI-12: 5. Security and privacy

**Requirement:** Storage holding personal data must be encrypted at rest.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-12  
**Checked by:** rule: rego.storage_encryption, confidence 1.00  

> Storage holding personal data must be encrypted at rest.

**Rationale:** aws_s3_bucket.transcripts has server-side encryption

**Evidence:**
- `infra/main.tf:19`
  ```
  resource "aws_s3_bucket" "transcripts" {
  ```

**Deterministic checks:**
- `rego.storage_encryption` (rego): pass — aws_s3_bucket.transcripts has server-side encryption

### ✅ compliant — RAI-13: 5. Security and privacy

**Requirement:** Personal data (names, e-mail addresses, phone numbers) must not be written to application logs in clear text.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-13  
**Checked by:** keyword baseline, confidence 0.50  

> Personal data (names, e-mail addresses, phone numbers) must not be written to application logs in clear text.

**Rationale:** Keyword baseline: a compliance pattern of nl.pii_minimisation matched.

**Evidence:**
- `src/helpbot/interaction_log.py:12`
  ```
  def redact(text: str) -> str:
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "5. Security and privacy Personal data (names, e-mail addresses, phone numbers) must not be written to application logs in clear text. log email name phone redact pseudonym hash pii"} → 5 ranked chunks
  - `grep` {"pattern": "log\|email\|name\|phone\|redact\|pseudonym"} → 30 matching lines in 7 files

</details>

### ✅ compliant — RAI-14: 5. Security and privacy

**Requirement:** Databases must not be reachable from the public internet.  
**Source:** Acme Corp — Responsible AI and Engineering Policy (v2.1), RAI-14  
**Checked by:** rule: rego.no_open_ingress, confidence 1.00  

> Databases must not be reachable from the public internet.

**Rationale:** aws_security_group.lb has no unrestricted non-web ingress

**Evidence:**
- `infra/main.tf:64`
  ```
  resource "aws_security_group" "lb" {
  ```

**Deterministic checks:**
- `rego.db_not_public` (rego): inconclusive — Databases are not publicly accessible: no matching resources to check
- `rego.no_open_ingress` (rego): pass — aws_security_group.lb has no unrestricted non-web ingress

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\internal_responsible_ai.md` sha256 `b7e3c5e9b3a4a263…`; application fingerprint `d55061359011dcf5…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.3s.

<details><summary>Per-requirement agent trace</summary>

- **RAI-01**: rule_mapper (rules ['rego.log_retention', 'nl.decision_logging'] (heuristic)) → rule_engine (rego.log_retention=pass) → citation_verifier (accepted)
- **RAI-02**: rule_mapper (rules ['rego.log_retention', 'nl.decision_logging'] (heuristic)) → rule_engine (rego.log_retention=pass) → citation_verifier (accepted)
- **RAI-03**: rule_mapper (rules ['nl.human_override'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 7 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **RAI-04**: rule_mapper (rules ['nl.stop_mechanism'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 6 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **RAI-05**: rule_mapper (rules ['yaml.ai_disclosure_ui', 'nl.ai_interaction_disclosure'] (heuristic)) → rule_engine (yaml.ai_disclosure_ui=pass) → citation_verifier (accepted)
- **RAI-06**: rule_mapper (rules ['yaml.ai_content_marking', 'nl.synthetic_content_marking'] (heuristic)) → rule_engine (yaml.ai_content_marking=pass) → citation_verifier (accepted)
- **RAI-07**: rule_mapper (rules ['yaml.model_card_present'] (heuristic)) → rule_engine (yaml.model_card_present=pass) → citation_verifier (accepted)
- **RAI-08**: rule_mapper (rules ['yaml.model_card_present', 'yaml.model_card_current'] (heuristic)) → rule_engine (yaml.model_card_present=pass; yaml.model_card_current=pass) → citation_verifier (accepted)
- **RAI-09**: rule_mapper (rules ['yaml.datasheet_present', 'nl.data_origin'] (heuristic)) → rule_engine (yaml.datasheet_present=pass) → citation_verifier (accepted)
- **RAI-10**: rule_mapper (rules ['yaml.no_hardcoded_secrets'] (heuristic)) → rule_engine (yaml.no_hardcoded_secrets=pass) → citation_verifier (accepted)
- **RAI-11**: rule_mapper (rules ['rego.docker_non_root', 'rego.k8s_non_root'] (heuristic)) → rule_engine (rego.docker_non_root=fail; rego.k8s_non_root=fail) → citation_verifier (accepted)
- **RAI-12**: rule_mapper (rules ['rego.storage_encryption'] (heuristic)) → rule_engine (rego.storage_encryption=pass) → citation_verifier (accepted)
- **RAI-13**: rule_mapper (rules ['nl.pii_minimisation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **RAI-14**: rule_mapper (rules ['rego.db_not_public', 'rego.no_open_ingress'] (heuristic)) → rule_engine (rego.db_not_public=inconclusive; rego.no_open_ingress=pass) → citation_verifier (accepted)

</details>
