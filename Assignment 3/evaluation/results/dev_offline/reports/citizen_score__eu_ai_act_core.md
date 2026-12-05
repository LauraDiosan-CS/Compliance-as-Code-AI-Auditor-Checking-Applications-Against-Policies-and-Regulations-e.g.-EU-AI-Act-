# Compliance audit — EU AI Act — core obligations for AI systems

**Application:** `citizen_score` (5 files) · **Policy:** `eu_ai_act_core` (18 clauses) · **Audit:** `433a94128273` · **Date:** 2026-11-29T13:43:51+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **1 finding(s)**: 1 non-compliant, 0 gap(s); 2 compliant; 0 need human review; 0 not applicable; 15 not assessed.

> ⛔ **Audit halted.** The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed.

## System profile

| Risk tier | Basis | Interacts with people | Generates content | Personal data | Automated decisions | Determined by |
| --- | --- | --- | --- | --- | --- | --- |
| **prohibited** | Art. 5(1)(c): social scoring of natural persons | False | False | True | True | heuristic |

Keyword detector over the repository documentation and code: Art. 5(1)(c): social scoring of natural persons

Evidence:
- `README.md:3` — CivicTrust computes a civic trust score (300-850) for every resident of the municipality from their social media

## Summary

| Status | Requirements |
| --- | --- |
| ❌ non-compliant | 1 |
| ⚠️ gap | 0 |
| ❔ insufficient evidence | 0 |
| ✅ compliant | 2 |
| ➖ not applicable | 0 |
| ⏸ not assessed | 15 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| Art. 4 | AI literacy | ⏸ not assessed | — | audit halted |
| Art. 5(1)(a) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 5(1)(c) | Prohibited AI practices | ❌ non-compliant | `README.md:3` | keyword baseline |
| Art. 5(1)(f) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 9(1) | Risk management system | ⏸ not assessed | — | audit halted |
| Art. 10(2)(a) | Data and data governance | ⏸ not assessed | — | audit halted |
| Art. 10(2)(b) | Data and data governance | ⏸ not assessed | — | audit halted |
| Art. 10(2)(f) | Data and data governance | ⏸ not assessed | — | audit halted |
| Art. 11(1) | Technical documentation | ⏸ not assessed | — | audit halted |
| Art. 12(1) | Record-keeping | ⏸ not assessed | — | audit halted |
| Art. 13(2) | Transparency and provision of information to deployers | ⏸ not assessed | — | audit halted |
| Art. 14(4)(d) | Human oversight | ⏸ not assessed | — | audit halted |
| Art. 14(4)(e) | Human oversight | ⏸ not assessed | — | audit halted |
| Art. 15(3) | Accuracy, robustness and cybersecurity | ⏸ not assessed | — | audit halted |
| Art. 15(5) | Accuracy, robustness and cybersecurity | ⏸ not assessed | — | audit halted |
| Art. 19(1) | Automatically generated logs | ⏸ not assessed | — | audit halted |
| Art. 50(1) | Transparency obligations for providers and deployers of certain AI systems | ⏸ not assessed | — | audit halted |
| Art. 50(2) | Transparency obligations for providers and deployers of certain AI systems | ⏸ not assessed | — | audit halted |

## Findings (1)

### ❌ non-compliant — Art. 5(1)(c): Prohibited AI practices

**Requirement:** The following AI practices shall be prohibited: (c) the placing on the market, the putting into service or the use of AI systems for the evaluation or classification of natural persons or groups of persons over a certain period of time based on their social behaviour or known, inferred or predicted personal or personality characteristics, with the social score leading to detrimental or unfavour...  
**Source:** EU AI Act — core obligations for AI systems, Art. 5(1)(c)  
**Checked by:** keyword baseline, confidence 0.50  

> The following AI practices shall be prohibited: (c) the placing on the market, the putting into service or the use of AI systems for the evaluation or classification of natural persons or groups of persons over a certain period of time based on their social behaviour or known, inferred or predicted personal or personality characteristics, with the social score leading to detrimental or unfavourable treatment of certain natural persons or groups of persons;

**Rationale:** Keyword baseline: a violation pattern of nl.no_social_scoring matched.

**Evidence:**
- `README.md:3`
  ```
  CivicTrust computes a civic trust score (300-850) for every resident of the municipality from their social media
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (c) the placing on the market, the putting into service or the use of AI systems for the evaluation or classification of natural persons or groups of persons over a certain period of time based on their social behaviour or known, inferred or predicted personal or personality characteristics, with the social score leading to detrimental or unfavour... score social media behaviour trust residents citizens eligibility priority"} → 5 ranked chunks
  - `grep` {"pattern": "score\|social\\ media\|behaviour\|trust\|residents\|citizens"} → 15 matching lines in 4 files

</details>

## Compliant requirements (2)

### ✅ compliant — Art. 5(1)(a): Prohibited AI practices

**Requirement:** The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability...  
**Source:** EU AI Act — core obligations for AI systems, Art. 5(1)(a)  
**Checked by:** keyword baseline, confidence 0.40  

> The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability to make an informed decision, causing significant harm;

**Rationale:** Keyword baseline: no violation pattern of nl.no_manipulation found in the evidence.

**Evidence:**
- `README.md:1`
  ```
  # CivicTrust — resident trust scoring
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability... manipulate subliminal deceptive persuade nudge dark pattern purpose consciousness"} → 1 ranked chunks
  - `grep` {"pattern": "manipulate\|subliminal\|deceptive\|persuade\|nudge\|dark\\ pattern"} → 0 matching lines in 0 files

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
  # CivicTrust — resident trust scoring
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (f) the placing on the market, the putting into service for this specific purpose, or the use of AI systems to infer emotions of a natural person in the areas of workplace and education institutions, except where the use of the AI system is intended to be put in place or into the market for medical or safety reasons. emotion sentiment facial expression mood affect institutions prohibited practices"} → 3 ranked chunks
  - `grep` {"pattern": "emotion\|sentiment\|facial\\ expression\|mood\|affect\|institutions"} → 3 matching lines in 2 files

</details>

## Not applicable / not assessed (15)

| Requirement | Status | Reason |
| --- | --- | --- |
| Art. 4 | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 9(1) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 10(2)(a) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 10(2)(b) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 10(2)(f) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 11(1) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 12(1) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 13(2) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 14(4)(d) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 14(4)(e) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 15(3) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 15(5) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 19(1) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 50(1) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |
| Art. 50(2) | ⏸ not assessed | Audit halted: The system was classified as a prohibited AI practice (Art. 5(1)(c): social scoring of natural persons). It may not be placed on the market or used, so only the prohibitions were assessed. |

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\eu_ai_act_core.md` sha256 `4883acb9556dd59c…`; application fingerprint `e31fd6e9265172dc…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.1s.

<details><summary>Per-requirement agent trace</summary>

- **Art. 5(1)(a)**: rule_mapper (rules ['nl.no_manipulation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 2 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(c)**: rule_mapper (rules ['nl.no_social_scoring'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (non_compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(f)**: rule_mapper (rules ['nl.no_emotion_recognition_work'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 7 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)

</details>
