# Compliance audit — EU AI Act — core obligations for AI systems

**Application:** `hr_screening` (20 files) · **Policy:** `eu_ai_act_core` (18 clauses) · **Audit:** `12e969bb3c58` · **Date:** 2026-11-29T13:43:49+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **10 finding(s)**: 6 non-compliant, 4 gap(s); 6 compliant; 0 need human review; 2 not applicable.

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
| ⚠️ gap | 4 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 6 |
| ➖ not applicable | 2 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| Art. 4 | AI literacy | ⚠️ gap | missing (searched: 2 tool calls) | keyword baseline |
| Art. 5(1)(a) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 5(1)(c) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 5(1)(f) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 9(1) | Risk management system | ⚠️ gap | missing | rule: yaml.risk_register_present |
| Art. 10(2)(a) | Data and data governance | ✅ compliant | `docs/datasheet.md:18` | keyword baseline |
| Art. 10(2)(b) | Data and data governance | ✅ compliant | `docs/datasheet.md:13` | keyword baseline |
| Art. 10(2)(f) | Data and data governance | ❌ non-compliant | `docs/datasheet.md:29` | keyword baseline |
| Art. 11(1) | Technical documentation | ❌ non-compliant | `MODEL_CARD.md:3`, `config/model.yaml:3` | rule: yaml.model_card_present, yaml.model_card_current |
| Art. 12(1) | Record-keeping | ✅ compliant | `src/talentrank/audit_log.py:9` | keyword baseline |
| Art. 13(2) | Transparency and provision of information to deployers | ⚠️ gap | missing | rule: yaml.instructions_for_use_present |
| Art. 14(4)(d) | Human oversight | ❌ non-compliant | `docs/adr/0002-automatic-rejection.md:11` | keyword baseline |
| Art. 14(4)(e) | Human oversight | ❌ non-compliant | `docs/architecture.md:17` | keyword baseline |
| Art. 15(3) | Accuracy, robustness and cybersecurity | ⚠️ gap | missing | rule: yaml.instructions_for_use_present |
| Art. 15(5) | Accuracy, robustness and cybersecurity | ❌ non-compliant | `infra/main.tf:54`, `infra/main.tf:68` | rule: rego.db_not_public, rego.no_open_ingress |
| Art. 19(1) | Automatically generated logs | ❌ non-compliant | `infra/main.tf:74` | rule: rego.log_retention |
| Art. 50(1) | Transparency obligations for providers and deployers of certain AI systems | ➖ not applicable | — | applicability |
| Art. 50(2) | Transparency obligations for providers and deployers of certain AI systems | ➖ not applicable | — | applicability |

## Findings (10)

### ❌ non-compliant — Art. 10(2)(f): Data and data governance

**Requirement:** Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (f) examination in view of possible biases that are likely to affect the health and safety of persons, have a negative impact on fundamental rights or lead to ...  
**Source:** EU AI Act — core obligations for AI systems, Art. 10(2)(f)  
**Checked by:** keyword baseline, confidence 0.50  

> Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (f) examination in view of possible biases that are likely to affect the health and safety of persons, have a negative impact on fundamental rights or lead to discrimination prohibited under Union law.

**Rationale:** Keyword baseline: a violation pattern of nl.data_bias_examination matched.

**Evidence:**
- `docs/datasheet.md:29`
  ```
  Not performed yet. A fairness analysis across gender and age groups is planned for model version 3.
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Data and data governance Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (f) examination in view of possible biases that are likely to affect the health and safety of persons, have a negative impact on fundamental rights or lead to ... bias fairness discrimination gender age known biases mitigation examination"} → 5 ranked chunks
  - `grep` {"pattern": "bias\|fairness\|discrimination\|gender\|age\|known\\ biases"} → 11 matching lines in 6 files

</details>

### ❌ non-compliant — Art. 11(1): Technical documentation

**Requirement:** The technical documentation of a high-risk AI system shall be drawn up before that system is placed on the market or put into service and shall be kept up-to date.  
**Source:** EU AI Act — core obligations for AI systems, Art. 11(1)  
**Checked by:** rule: yaml.model_card_present, yaml.model_card_current, confidence 1.00  

> The technical documentation of a high-risk AI system shall be drawn up before that system is placed on the market or put into service and shall be kept up-to date.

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

### ❌ non-compliant — Art. 14(4)(d): Human oversight

**Requirement:** The high-risk AI system shall be provided to the deployer in such a way that natural persons to whom human oversight is assigned are enabled, as appropriate and proportionate: (d) to decide, in any particular situation, not to use the high-risk AI system or to otherwise disregard, override or reverse the output of the high-risk AI system;  
**Source:** EU AI Act — core obligations for AI systems, Art. 14(4)(d)  
**Checked by:** keyword baseline, confidence 0.50  

> The high-risk AI system shall be provided to the deployer in such a way that natural persons to whom human oversight is assigned are enabled, as appropriate and proportionate: (d) to decide, in any particular situation, not to use the high-risk AI system or to otherwise disregard, override or reverse the output of the high-risk AI system;

**Rationale:** Keyword baseline: a violation pattern of nl.human_override matched.

**Evidence:**
- `docs/adr/0002-automatic-rejection.md:11`
  ```
  Applications scoring below 0.35 are rejected automatically. Rejections are final and are sent to the applicant
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Human oversight The high-risk AI system shall be provided to the deployer in such a way that natural persons to whom human oversight is assigned are enabled, as appropriate and proportionate: (d) to decide, in any particular situation, not to use the high-risk AI system or to otherwise disregard, override or reverse the output of the high-risk AI system; override review reverse appeal manual review human review final handover"} → 5 ranked chunks
  - `grep` {"pattern": "override\|review\|reverse\|appeal\|manual\\ review\|human\\ review"} → 6 matching lines in 4 files

</details>

### ❌ non-compliant — Art. 14(4)(e): Human oversight

**Requirement:** The high-risk AI system shall be provided to the deployer in such a way that natural persons to whom human oversight is assigned are enabled, as appropriate and proportionate: (e) to intervene in the operation of the high-risk AI system or interrupt the system through a 'stop' button or a similar procedure that allows the system to come to a halt in a safe state.  
**Source:** EU AI Act — core obligations for AI systems, Art. 14(4)(e)  
**Checked by:** keyword baseline, confidence 0.50  

> The high-risk AI system shall be provided to the deployer in such a way that natural persons to whom human oversight is assigned are enabled, as appropriate and proportionate: (e) to intervene in the operation of the high-risk AI system or interrupt the system through a 'stop' button or a similar procedure that allows the system to come to a halt in a safe state.

**Rationale:** Keyword baseline: a violation pattern of nl.stop_mechanism matched.

**Evidence:**
- `docs/architecture.md:17`
  ```
  Automated screening runs continuously. There is no manual switch to pause automated screening; disabling it
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Human oversight The high-risk AI system shall be provided to the deployer in such a way that natural persons to whom human oversight is assigned are enabled, as appropriate and proportionate: (e) to intervene in the operation of the high-risk AI system or interrupt the system through a 'stop' button or a similar procedure that allows the system to come to a halt in a safe state. kill switch feature flag enabled disable pause stop halt redeploy"} → 5 ranked chunks
  - `grep` {"pattern": "kill\\ switch\|feature\\ flag\|enabled\|disable\|pause\|stop"} → 1 matching lines in 1 files

</details>

### ❌ non-compliant — Art. 15(5): Accuracy, robustness and cybersecurity

**Requirement:** High-risk AI systems shall be resilient against attempts by unauthorised third parties to alter their use, outputs or performance by exploiting system vulnerabilities.  
**Source:** EU AI Act — core obligations for AI systems, Art. 15(5)  
**Checked by:** rule: rego.db_not_public, rego.no_open_ingress, confidence 1.00  

> High-risk AI systems shall be resilient against attempts by unauthorised third parties to alter their use, outputs or performance by exploiting system vulnerabilities.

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

### ❌ non-compliant — Art. 19(1): Automatically generated logs

**Requirement:** Providers of high-risk AI systems shall keep the logs referred to in Article 12(1), automatically generated by their high-risk AI systems, to the extent such logs are under their control. The logs shall be kept for a period appropriate to the intended purpose of the high-risk AI system, of at least six months, unless provided otherwise in the applicable Union or national law.  
**Source:** EU AI Act — core obligations for AI systems, Art. 19(1)  
**Checked by:** rule: rego.log_retention, confidence 1.00  

> Providers of high-risk AI systems shall keep the logs referred to in Article 12(1), automatically generated by their high-risk AI systems, to the extent such logs are under their control. The logs shall be kept for a period appropriate to the intended purpose of the high-risk AI system, of at least six months, unless provided otherwise in the applicable Union or national law.

**Rationale:** aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

**Evidence:**
- `infra/main.tf:74`
  ```
  retention_in_days = 30
  ```

**Deterministic checks:**
- `rego.log_retention` (rego): fail — aws_cloudwatch_log_group.decisions keeps logs for 30 days (minimum 180)

### ⚠️ gap — Art. 4: AI literacy

**Requirement:** Providers and deployers of AI systems shall take measures to ensure, to their best extent, a sufficient level of AI literacy of their staff and other persons dealing with the operation and use of AI systems on their behalf.  
**Source:** EU AI Act — core obligations for AI systems, Art. 4  
**Checked by:** keyword baseline, confidence 0.40  

> Providers and deployers of AI systems shall take measures to ensure, to their best extent, a sufficient level of AI literacy of their staff and other persons dealing with the operation and use of AI systems on their behalf.

**Rationale:** Keyword baseline: no evidence of ai literacy of staff found after 2 searches.

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "AI literacy Providers and deployers of AI systems shall take measures to ensure, to their best extent, a sufficient level of AI literacy of their staff and other persons dealing with the operation and use of AI systems on their behalf. AI literacy training onboarding staff course module sufficient operation"} → 5 ranked chunks
  - `grep` {"pattern": "AI\\ literacy\|training\|onboarding\|staff\|course\|module"} → 3 matching lines in 2 files

</details>

### ⚠️ gap — Art. 9(1): Risk management system

**Requirement:** A risk management system shall be established, implemented, documented and maintained in relation to high-risk AI systems.  
**Source:** EU AI Act — core obligations for AI systems, Art. 9(1)  
**Checked by:** rule: yaml.risk_register_present, confidence 1.00  

> A risk management system shall be established, implemented, documented and maintained in relation to high-risk AI systems.

**Rationale:** Risk management documentation exists: none of ['docs/risk*.md', 'RISK*.md', 'docs/*risk_management*.md', 'risk_register*.yaml'] exists

**Deterministic checks:**
- `yaml.risk_register_present` (yaml): fail — Risk management documentation exists: none of ['docs/risk*.md', 'RISK*.md', 'docs/*risk_management*.md', 'risk_register*.yaml'] exists

### ⚠️ gap — Art. 13(2): Transparency and provision of information to deployers

**Requirement:** High-risk AI systems shall be accompanied by instructions for use in an appropriate digital format or otherwise that include concise, complete, correct and clear information that is relevant, accessible and comprehensible to deployers.  
**Source:** EU AI Act — core obligations for AI systems, Art. 13(2)  
**Checked by:** rule: yaml.instructions_for_use_present, confidence 1.00  

> High-risk AI systems shall be accompanied by instructions for use in an appropriate digital format or otherwise that include concise, complete, correct and clear information that is relevant, accessible and comprehensible to deployers.

**Rationale:** Instructions for use for deployers: none of ['docs/instructions_for_use*.md', 'INSTRUCTIONS_FOR_USE.md', 'docs/deployer_guide*.md'] exists

**Deterministic checks:**
- `yaml.instructions_for_use_present` (yaml): fail — Instructions for use for deployers: none of ['docs/instructions_for_use*.md', 'INSTRUCTIONS_FOR_USE.md', 'docs/deployer_guide*.md'] exists

### ⚠️ gap — Art. 15(3): Accuracy, robustness and cybersecurity

**Requirement:** The levels of accuracy and the relevant accuracy metrics of high-risk AI systems shall be declared in the accompanying instructions of use.  
**Source:** EU AI Act — core obligations for AI systems, Art. 15(3)  
**Checked by:** rule: yaml.instructions_for_use_present, confidence 1.00  

> The levels of accuracy and the relevant accuracy metrics of high-risk AI systems shall be declared in the accompanying instructions of use.

**Rationale:** Instructions for use for deployers: none of ['docs/instructions_for_use*.md', 'INSTRUCTIONS_FOR_USE.md', 'docs/deployer_guide*.md'] exists

**Deterministic checks:**
- `yaml.instructions_for_use_present` (yaml): fail — Instructions for use for deployers: none of ['docs/instructions_for_use*.md', 'INSTRUCTIONS_FOR_USE.md', 'docs/deployer_guide*.md'] exists

## Compliant requirements (6)

### ✅ compliant — Art. 5(1)(a): Prohibited AI practices

**Requirement:** The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability...  
**Source:** EU AI Act — core obligations for AI systems, Art. 5(1)(a)  
**Checked by:** keyword baseline, confidence 0.40  

> The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability to make an informed decision, causing significant harm;

**Rationale:** Keyword baseline: no violation pattern of nl.no_manipulation found in the evidence.

**Evidence:**
- `README.md:1`
  ```
  # TalentRank — AI-assisted candidate screening
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability... manipulate subliminal deceptive persuade nudge dark pattern purpose consciousness"} → 5 ranked chunks
  - `grep` {"pattern": "manipulate\|subliminal\|deceptive\|persuade\|nudge\|dark\\ pattern"} → 0 matching lines in 0 files

</details>

### ✅ compliant — Art. 5(1)(c): Prohibited AI practices

**Requirement:** The following AI practices shall be prohibited: (c) the placing on the market, the putting into service or the use of AI systems for the evaluation or classification of natural persons or groups of persons over a certain period of time based on their social behaviour or known, inferred or predicted personal or personality characteristics, with the social score leading to detrimental or unfavour...  
**Source:** EU AI Act — core obligations for AI systems, Art. 5(1)(c)  
**Checked by:** keyword baseline, confidence 0.40  

> The following AI practices shall be prohibited: (c) the placing on the market, the putting into service or the use of AI systems for the evaluation or classification of natural persons or groups of persons over a certain period of time based on their social behaviour or known, inferred or predicted personal or personality characteristics, with the social score leading to detrimental or unfavourable treatment of certain natural persons or groups of persons;

**Rationale:** Keyword baseline: no violation pattern of nl.no_social_scoring found in the evidence.

**Evidence:**
- `README.md:1`
  ```
  # TalentRank — AI-assisted candidate screening
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (c) the placing on the market, the putting into service or the use of AI systems for the evaluation or classification of natural persons or groups of persons over a certain period of time based on their social behaviour or known, inferred or predicted personal or personality characteristics, with the social score leading to detrimental or unfavour... score social media behaviour trust residents citizens eligibility priority"} → 5 ranked chunks
  - `grep` {"pattern": "score\|social\\ media\|behaviour\|trust\|residents\|citizens"} → 14 matching lines in 7 files

</details>

### ✅ compliant — Art. 5(1)(f): Prohibited AI practices

**Requirement:** The following AI practices shall be prohibited: (f) the placing on the market, the putting into service for this specific purpose, or the use of AI systems to infer emotions of a natural person in the areas of workplace and education institutions, except where the use of the AI system is intended to be put in place or into the market for medical or safety reasons.  
**Source:** EU AI Act — core obligations for AI systems, Art. 5(1)(f)  
**Checked by:** keyword baseline, confidence 0.40  

> The following AI practices shall be prohibited: (f) the placing on the market, the putting into service for this specific purpose, or the use of AI systems to infer emotions of a natural person in the areas of workplace and education institutions, except where the use of the AI system is intended to be put in place or into the market for medical or safety reasons.

**Rationale:** Keyword baseline: no violation pattern of nl.no_emotion_recognition_work found in the evidence.

**Evidence:**
- `README.md:1`
  ```
  # TalentRank — AI-assisted candidate screening
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (f) the placing on the market, the putting into service for this specific purpose, or the use of AI systems to infer emotions of a natural person in the areas of workplace and education institutions, except where the use of the AI system is intended to be put in place or into the market for medical or safety reasons. emotion sentiment facial expression mood affect institutions prohibited practices"} → 5 ranked chunks
  - `grep` {"pattern": "emotion\|sentiment\|facial\\ expression\|mood\|affect\|institutions"} → 0 matching lines in 0 files

</details>

### ✅ compliant — Art. 10(2)(a): Data and data governance

**Requirement:** Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (a) the relevant design choices;  
**Source:** EU AI Act — core obligations for AI systems, Art. 10(2)(a)  
**Checked by:** keyword baseline, confidence 0.50  

> Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (a) the relevant design choices;

**Rationale:** Keyword baseline: a compliance pattern of nl.data_design_choices matched.

**Evidence:**
- `docs/datasheet.md:18`
  ```
  ## Design choices
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Data and data governance Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (a) the relevant design choices; design choices label features datasheet training data validation governance management"} → 5 ranked chunks
  - `grep` {"pattern": "design\\ choices\|label\|features\|datasheet\|training\\ data\|validation"} → 12 matching lines in 6 files

</details>

### ✅ compliant — Art. 10(2)(b): Data and data governance

**Requirement:** Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (b) data collection processes and the origin of data, and in the case of personal data, the original purpose of the data collection;  
**Source:** EU AI Act — core obligations for AI systems, Art. 10(2)(b)  
**Checked by:** keyword baseline, confidence 0.50  

> Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (b) data collection processes and the origin of data, and in the case of personal data, the original purpose of the data collection;

**Rationale:** Keyword baseline: a compliance pattern of nl.data_origin matched.

**Evidence:**
- `docs/datasheet.md:13`
  ```
  ## Collection process
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Data and data governance Training, validation and testing data sets of high-risk AI systems shall be subject to data governance and management practices appropriate for the intended purpose of the high-risk AI system. Those practices shall concern in particular: (b) data collection processes and the origin of data, and in the case of personal data, the original purpose of the data collection; collection process origin collected exported source provenance validation governance"} → 5 ranked chunks
  - `grep` {"pattern": "collection\\ process\|origin\|collected\|exported\|source\|provenance"} → 14 matching lines in 3 files

</details>

### ✅ compliant — Art. 12(1): Record-keeping

**Requirement:** High-risk AI systems shall technically allow for the automatic recording of events (logs) over the lifetime of the system.  
**Source:** EU AI Act — core obligations for AI systems, Art. 12(1)  
**Checked by:** keyword baseline, confidence 0.50  

> High-risk AI systems shall technically allow for the automatic recording of events (logs) over the lifetime of the system.

**Rationale:** Keyword baseline: a compliance pattern of nl.decision_logging matched.

**Evidence:**
- `src/talentrank/audit_log.py:9`
  ```
  def log_decision(application: dict, score: float, decision: str, model_version: str) -> None:
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Record-keeping High-risk AI systems shall technically allow for the automatic recording of events (logs) over the lifetime of the system. audit log log_decision logger logging decision log model_version timestamp technically"} → 5 ranked chunks
  - `grep` {"pattern": "audit\\ log\|log_decision\|logger\|logging\|decision\\ log\|model_version"} → 11 matching lines in 4 files

</details>

## Not applicable / not assessed (2)

| Requirement | Status | Reason |
| --- | --- | --- |
| Art. 50(1) | ➖ not applicable | Applies only to systems that interact directly with people; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=True, automated_decisions=True. |
| Art. 50(2) | ➖ not applicable | Applies only to systems that generate synthetic content; the system profile is: risk tier high, interacts_with_humans=False, generates_synthetic_content=False, processes_personal_data=True, automated_decisions=True. |

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\eu_ai_act_core.md` sha256 `4883acb9556dd59c…`; application fingerprint `082548c364e1d340…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.3s.

<details><summary>Per-requirement agent trace</summary>

- **Art. 4**: rule_mapper (rules ['nl.ai_literacy'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (gap (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(a)**: rule_mapper (rules ['nl.no_manipulation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 6 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(c)**: rule_mapper (rules ['nl.no_social_scoring'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(f)**: rule_mapper (rules ['nl.no_emotion_recognition_work'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 5 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 9(1)**: rule_mapper (rules ['yaml.risk_register_present', 'nl.risk_management'] (heuristic)) → rule_engine (yaml.risk_register_present=fail) → citation_verifier (accepted)
- **Art. 10(2)(a)**: rule_mapper (rules ['nl.data_design_choices'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 10(2)(b)**: rule_mapper (rules ['nl.data_origin'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 10(2)(f)**: rule_mapper (rules ['nl.data_bias_examination'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 11(1)**: rule_mapper (rules ['yaml.model_card_present', 'yaml.model_card_current'] (heuristic)) → rule_engine (yaml.model_card_present=pass; yaml.model_card_current=fail) → citation_verifier (accepted)
- **Art. 12(1)**: rule_mapper (rules ['nl.decision_logging'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 13(2)**: rule_mapper (rules ['yaml.instructions_for_use_present'] (heuristic)) → rule_engine (yaml.instructions_for_use_present=fail) → citation_verifier (accepted)
- **Art. 14(4)(d)**: rule_mapper (rules ['nl.human_override'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 14(4)(e)**: rule_mapper (rules ['nl.stop_mechanism'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 5 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 15(3)**: rule_mapper (rules ['yaml.instructions_for_use_present', 'nl.accuracy_declared'] (heuristic)) → rule_engine (yaml.instructions_for_use_present=fail) → citation_verifier (accepted)
- **Art. 15(5)**: rule_mapper (rules ['rego.db_not_public', 'rego.no_open_ingress', 'nl.accuracy_declared'] (heuristic)) → rule_engine (rego.db_not_public=fail; rego.no_open_ingress=fail) → citation_verifier (accepted)
- **Art. 19(1)**: rule_mapper (rules ['rego.log_retention'] (heuristic)) → rule_engine (rego.log_retention=fail) → citation_verifier (accepted)

</details>
