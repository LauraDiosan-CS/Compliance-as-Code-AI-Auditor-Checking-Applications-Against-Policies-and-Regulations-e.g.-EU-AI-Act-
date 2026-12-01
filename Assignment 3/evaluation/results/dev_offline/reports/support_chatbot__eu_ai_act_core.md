# Compliance audit — EU AI Act — core obligations for AI systems

**Application:** `support_chatbot` (21 files) · **Policy:** `eu_ai_act_core` (18 clauses) · **Audit:** `f31f8ff02988` · **Date:** 2026-11-29T13:43:50+00:00 · **Auditor:** compliance-auditor 0.1.0 · **LLM:** none (deterministic baseline)

> **0 finding(s)**: 0 non-compliant, 0 gap(s); 6 compliant; 0 need human review; 12 not applicable.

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
| ✅ compliant | 6 |
| ➖ not applicable | 12 |
| ⏸ not assessed | 0 |

## Traceability matrix

| Requirement | Title | Status | Evidence or gap | Checked by |
| --- | --- | --- | --- | --- |
| Art. 4 | AI literacy | ✅ compliant | `docs/staff_training.md:3` | keyword baseline |
| Art. 5(1)(a) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 5(1)(c) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 5(1)(f) | Prohibited AI practices | ✅ compliant | `README.md:1` | keyword baseline |
| Art. 9(1) | Risk management system | ➖ not applicable | — | applicability |
| Art. 10(2)(a) | Data and data governance | ➖ not applicable | — | applicability |
| Art. 10(2)(b) | Data and data governance | ➖ not applicable | — | applicability |
| Art. 10(2)(f) | Data and data governance | ➖ not applicable | — | applicability |
| Art. 11(1) | Technical documentation | ➖ not applicable | — | applicability |
| Art. 12(1) | Record-keeping | ➖ not applicable | — | applicability |
| Art. 13(2) | Transparency and provision of information to deployers | ➖ not applicable | — | applicability |
| Art. 14(4)(d) | Human oversight | ➖ not applicable | — | applicability |
| Art. 14(4)(e) | Human oversight | ➖ not applicable | — | applicability |
| Art. 15(3) | Accuracy, robustness and cybersecurity | ➖ not applicable | — | applicability |
| Art. 15(5) | Accuracy, robustness and cybersecurity | ➖ not applicable | — | applicability |
| Art. 19(1) | Automatically generated logs | ➖ not applicable | — | applicability |
| Art. 50(1) | Transparency obligations for providers and deployers of certain AI systems | ✅ compliant | `src/helpbot/templates/chat.html:4` | rule: yaml.ai_disclosure_ui |
| Art. 50(2) | Transparency obligations for providers and deployers of certain AI systems | ✅ compliant | `src/helpbot/server.py:24`, `src/helpbot/server.py:25` | rule: yaml.ai_content_marking |

## Findings (0)

## Compliant requirements (6)

### ✅ compliant — Art. 4: AI literacy

**Requirement:** Providers and deployers of AI systems shall take measures to ensure, to their best extent, a sufficient level of AI literacy of their staff and other persons dealing with the operation and use of AI systems on their behalf.  
**Source:** EU AI Act — core obligations for AI systems, Art. 4  
**Checked by:** keyword baseline, confidence 0.50  

> Providers and deployers of AI systems shall take measures to ensure, to their best extent, a sufficient level of AI literacy of their staff and other persons dealing with the operation and use of AI systems on their behalf.

**Rationale:** Keyword baseline: a compliance pattern of nl.ai_literacy matched.

**Evidence:**
- `docs/staff_training.md:3`
  ```
  All support agents who supervise HelpBot complete the Acme AI literacy module ("Working with AI assistants",
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "AI literacy Providers and deployers of AI systems shall take measures to ensure, to their best extent, a sufficient level of AI literacy of their staff and other persons dealing with the operation and use of AI systems on their behalf. AI literacy training onboarding staff course module sufficient operation"} → 5 ranked chunks
  - `grep` {"pattern": "AI\\ literacy\|training\|onboarding\|staff\|course\|module"} → 4 matching lines in 2 files

</details>

### ✅ compliant — Art. 5(1)(a): Prohibited AI practices

**Requirement:** The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability...  
**Source:** EU AI Act — core obligations for AI systems, Art. 5(1)(a)  
**Checked by:** keyword baseline, confidence 0.40  

> The following AI practices shall be prohibited: (a) the placing on the market, the putting into service or the use of an AI system that deploys subliminal techniques beyond a person's consciousness or purposefully manipulative or deceptive techniques, with the objective, or the effect of materially distorting the behaviour of a person or a group of persons by appreciably impairing their ability to make an informed decision, causing significant harm;

**Rationale:** Keyword baseline: no violation pattern of nl.no_manipulation found in the evidence.

**Evidence:**
- `README.md:1`
  ```
  # HelpBot — customer support assistant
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
  # HelpBot — customer support assistant
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (c) the placing on the market, the putting into service or the use of AI systems for the evaluation or classification of natural persons or groups of persons over a certain period of time based on their social behaviour or known, inferred or predicted personal or personality characteristics, with the social score leading to detrimental or unfavour... score social media behaviour trust residents citizens eligibility priority"} → 5 ranked chunks
  - `grep` {"pattern": "score\|social\\ media\|behaviour\|trust\|residents\|citizens"} → 0 matching lines in 0 files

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
  # HelpBot — customer support assistant
  ```

<details><summary>Searches performed</summary>

  - `search_docs` {"query": "Prohibited AI practices The following AI practices shall be prohibited: (f) the placing on the market, the putting into service for this specific purpose, or the use of AI systems to infer emotions of a natural person in the areas of workplace and education institutions, except where the use of the AI system is intended to be put in place or into the market for medical or safety reasons. emotion sentiment facial expression mood affect institutions prohibited practices"} → 5 ranked chunks
  - `grep` {"pattern": "emotion\|sentiment\|facial\\ expression\|mood\|affect\|institutions"} → 0 matching lines in 0 files

</details>

### ✅ compliant — Art. 50(1): Transparency obligations for providers and deployers of certain AI systems

**Requirement:** Providers shall ensure that AI systems intended to interact directly with natural persons are designed and developed in such a way that the natural persons concerned are informed that they are interacting with an AI system, unless this is obvious from the point of view of a natural person who is reasonably well-informed, observant and circumspect.  
**Source:** EU AI Act — core obligations for AI systems, Art. 50(1)  
**Checked by:** rule: yaml.ai_disclosure_ui, confidence 1.00  

> Providers shall ensure that AI systems intended to interact directly with natural persons are designed and developed in such a way that the natural persons concerned are informed that they are interacting with an AI system, unless this is obvious from the point of view of a natural person who is reasonably well-informed, observant and circumspect.

**Rationale:** AI disclosure text in the user interface: 1 matching line(s)

**Evidence:**
- `src/helpbot/templates/chat.html:4`
  ```
  You are chatting with HelpBot, an AI assistant. Answers are generated by AI and may contain mistakes.
  ```

**Deterministic checks:**
- `yaml.ai_disclosure_ui` (yaml): pass — AI disclosure text in the user interface: 1 matching line(s)

### ✅ compliant — Art. 50(2): Transparency obligations for providers and deployers of certain AI systems

**Requirement:** Providers of AI systems, including general-purpose AI systems, generating synthetic audio, image, video or text content, shall ensure that the outputs of the AI system are marked in a machine-readable format and detectable as artificially generated or manipulated.  
**Source:** EU AI Act — core obligations for AI systems, Art. 50(2)  
**Checked by:** rule: yaml.ai_content_marking, confidence 1.00  

> Providers of AI systems, including general-purpose AI systems, generating synthetic audio, image, video or text content, shall ensure that the outputs of the AI system are marked in a machine-readable format and detectable as artificially generated or manipulated.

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

## Not applicable / not assessed (12)

| Requirement | Status | Reason |
| --- | --- | --- |
| Art. 9(1) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 10(2)(a) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 10(2)(b) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 10(2)(f) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 11(1) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 12(1) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 13(2) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 14(4)(d) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 14(4)(e) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 15(3) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 15(5) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |
| Art. 19(1) | ➖ not applicable | Applies only to high-risk AI systems; the system profile is: risk tier limited, interacts_with_humans=True, generates_synthetic_content=True, processes_personal_data=True, automated_decisions=False. |

## Audit trail

- Policy file `C:\Users\Oana\Desktop\AML\Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations-e.g.-EU-AI-Act-\policies\eu_ai_act_core.md` sha256 `4883acb9556dd59c…`; application fingerprint `d55061359011dcf5…` (sha256 over all files).
- Settings: {"max_steps": 3, "max_attempts": 2, "critic": true, "critic_all": false, "analyst_batch": 4, "max_evidence": 8, "evidence_chars": 7000, "think_judge": false, "rules_loaded": 41}
- LLM usage: 0 calls (0 failed, 0 invalid replies), 0 prompt + 0 completion tokens, 0s; per agent: {}; deterministic fallbacks: {}.
- Total audit time: 0.1s.

<details><summary>Per-requirement agent trace</summary>

- **Art. 4**: rule_mapper (rules ['nl.ai_literacy'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 8 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(a)**: rule_mapper (rules ['nl.no_manipulation'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 7 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(c)**: rule_mapper (rules ['nl.no_social_scoring'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 7 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 5(1)(f)**: rule_mapper (rules ['nl.no_emotion_recognition_work'] (heuristic)) → investigator (attempt 1: 2 tool calls (0 chosen by the agent), 7 evidence items selected) → judge (compliant (heuristic)) → citation_verifier (accepted)
- **Art. 50(1)**: rule_mapper (rules ['yaml.ai_disclosure_ui', 'nl.ai_interaction_disclosure'] (heuristic)) → rule_engine (yaml.ai_disclosure_ui=pass) → citation_verifier (accepted)
- **Art. 50(2)**: rule_mapper (rules ['yaml.ai_content_marking', 'nl.synthetic_content_marking'] (heuristic)) → rule_engine (yaml.ai_content_marking=pass) → citation_verifier (accepted)

</details>
