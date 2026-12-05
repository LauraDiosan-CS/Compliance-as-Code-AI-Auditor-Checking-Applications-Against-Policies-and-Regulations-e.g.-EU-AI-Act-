# Assignment 3: Agentic Orchestration — New Experiments & Results

## 1. Motivation: from a fixed pipeline to agentic orchestration

Assignment 2 ended with two tracks: a fine-tuned SLM for Infrastructure-as-Code checks (Experiment 1, macro-F1 0.80
in-domain / 0.82 on the GCP holdout) and a fixed four-stage RAG pipeline for regulatory obligations (Experiment 2). The
second track did not produce usable audits: **275 of 300 requirements ended as `insufficient_evidence`**. The failure
analysis pointed to concrete causes:

| Experiment 2 failure | How Experiment 3 addresses it |
| --- | --- |
| 134 / 300 requirements routed to "deterministic" although no rule existed for the topic | a **Rule Mapper** agent chooses only from a real catalog of 41 rules (Rego, YAML, natural-language criteria) |
| 44 / 300 LLM batches unparseable, no retry | one requirement per call, schema-validated JSON, retry with the validation error, deterministic fallback |
| a single, weak retrieval pass | a **ReAct Evidence Investigator** with five repository tools and a step budget |
| evidence drawn from 292 unrelated repositories | every audit runs over **one concrete application repository** |
| the guardrail only checked that the cited file had been shown | a **line-level Citation Verifier** plus a **Critic** agent |

**Experiment 3** therefore asks: *can an agentic system, given a policy and one application repository, produce an
auditable compliance report whose verdicts are correct, grounded in real `file:line` evidence, and that generalises to an
application and a policy it was not built on?*

All code, data and results are under [`Assignment 3/`](../Assignment%203/README.md).

---

## 2. Experimental Setup

### 2.1 System under test

The auditor (`compliance_auditor` package) is a **LangGraph** state graph that coordinates six LLM agents and four
deterministic components. The phases are fixed (so audits are reproducible and explainable); inside each phase the agents
decide where to look, which tools to use and when the evidence is sufficient.

```mermaid
flowchart LR
    A([policy + app]) --> PA[Policy Analyst] --> RC[Risk Classifier] --> RM[Rule Mapper]
    RM -->|deterministic rule| RE[Rule Engine: OPA/Rego + YAML]
    RM -->|needs interpretation| INV[Evidence Investigator: ReAct]
    RE -->|inconclusive| INV
    INV --> JU[Compliance Judge] --> VE{Citation Verifier}
    VE -->|rejected| INV
    VE -->|compliant| CR{Critic} -->|not supported| INV
    VE --> REC[record] --> RW([Report: JSON / MD / HTML])
    CR --> REC
```

The graph as compiled by LangGraph during the experiment run:

<p align="center"><img src="assets/assignment3_langgraph.png" alt="LangGraph orchestration graph" width="300"></p>

| Component | Type | Role in the experiment |
| --- | --- | --- |
| Policy Analyst | LLM | clause → atomic, testable requirement (applicability is derived by regex, never guessed by the model) |
| Risk Classifier | LLM + keyword guardrail | EU AI Act tier and system profile, with verified citations; may not lower a tier the detector found |
| Rule Mapper | LLM | picks up to three catalog rules from a BM25 + `applies_when` shortlist, plans search terms and paths |
| Rule Engine | deterministic | 41 rules: Rego (OPA) on parsed Terraform / Kubernetes / Dockerfiles, YAML structural checks |
| Evidence Investigator | LLM, ReAct | seed search, then ≤ 3 tool calls (`grep`, `read_file`, `search_docs`, `list_files`, `parse_iac`) |
| Compliance Judge | LLM | `compliant` / `non_compliant` / `gap` / `insufficient_evidence`, citing evidence id + line + exact quote |
| Citation Verifier | deterministic | accepts a citation only if the quote exists in the cited file, inside the lines shown to the judge |
| Critic | LLM | reviews `compliant` verdicts; an unsupported one is re-investigated, then downgraded |

Every LLM agent has a **deterministic fallback**, so the same system without a model is the **deterministic baseline**
used throughout the experiment. A full description of each agent is in
[`Experiment3_Summary.md` §1](../Assignment%203/notebooks/experiments_success/Experiment3_Summary.md).

### 2.2 Benchmark: applications, policies and ground truth

Four demo applications were written with **planted, documented compliance properties**. The ground truth lives outside
the applications ([`evaluation/ground_truth/`](../Assignment%203/evaluation/ground_truth)) and may list alternative
defensible verdicts (`accept`) per clause.

| Application | Risk tier | Planted properties (examples) | Split |
| --- | --- | --- | --- |
| `hr_screening` (TalentRank) | high (Annex III 4) | 30-day log retention, automatic rejection without human review, no kill switch, outdated model card, public unencrypted DB, hard-coded key, e-mails in logs | development |
| `support_chatbot` (HelpBot) | limited (Art. 50) | AI disclosure and `ai_generated` marker present, PII redaction, lifecycle rules; container runs as root | development |
| `citizen_score` (CivicTrust) | prohibited (Art. 5(1)(c)) | social scoring for social housing → audit must halt | development |
| `credit_scoring` (CreditPilot) | high (Annex III 5(b)) | different vocabulary (journal, maintenance mode, overturn, `SYSTEM_CARD.md`), Azure instead of AWS; public PostgreSQL, 90-day retention, hard-coded token | **held-out** |

Policies ([`policies/`](../Assignment%203/policies)): EU AI Act articles 4, 5, 9–15, 19, 50; GDPR articles 5, 13, 22,
25, 30, 32, 35; an internal responsible-AI policy; a security checklist with explicit rule links; and the **unseen**
Northwind model-risk standard (held-out only).

| Suite | Audits | Clauses | Purpose |
| --- | --- | --- | --- |
| Development ([`suite.yaml`](../Assignment%203/evaluation/suite.yaml)) | 9 | 118 | used while writing the rules and prompts |
| Held-out ([`suite_heldout.yaml`](../Assignment%203/evaluation/suite_heldout.yaml)) | 3 | 39 | written **after the rule catalog was frozen**; measures generalisation (the analogue of the GCP OOD split of Experiment 1) |

### 2.3 Metrics

- **Verdict accuracy** and **macro-F1** over statuses (a verdict listed in `accept` counts as correct).
- **Finding precision / recall / F1**: detection of `non_compliant` or `gap`.
- **Evidence recall** (file / line ±3): correct `compliant` / `non_compliant` verdicts whose verified citations hit the gold evidence.
- **Citation precision** and **hallucination rate** of LLM-proposed citations (from the Citation Verifier).
- **Risk-tier accuracy**, LLM calls, tokens and wall-clock time.
- **Robustness**: consistency of verdicts under semantics-preserving perturbations.

### 2.4 Runs and models

All runs used the same dataset version (`37c4d92c729c`, 129 files), rules and metrics on a Kaggle T4 machine.

| Model | Backend | Notebook (executed copy) | Coverage |
| --- | --- | --- | --- |
| `gpt-4.1-mini` | Azure OpenAI, temperature 0 | [`gpt-4.ipynb`](../Assignment%203/notebooks/experiments_success/gpt-4.ipynb) (source: `Experiment3_Azure_Full_Kaggle.ipynb`) | **full run**: dev + held-out, all ablations, robustness, LLM-SAST |
| `gemini-3.5-flash-lite` | Google AI Studio, `reasoning_effort=minimal` | [`gemini.ipynb`](../Assignment%203/notebooks/experiments_success/gemini.ipynb) (source: `Experiment3_Gemini_Lean_Kaggle.ipynb`) | **lean run** (free tier, 500 req/day): held-out in three configurations + demo |

Configurations on the held-out suite:

| Run | Configuration |
| --- | --- |
| `heldout_offline` | deterministic baseline, no LLM |
| `heldout_agentic` | full agentic system (investigator loop, ≤ 2 attempts, Critic on) |
| `heldout_pipeline` | Experiment-2-style single pass: seed retrieval → judge (`--max-steps 0 --max-attempts 1 --no-critic`) |
| `heldout_no_critic` | full system without the Critic |
| `heldout_agentic_{hybrid,kg,dspy,all}` | full system + Hybrid RAG / knowledge graph / DSPy-optimized judge / all three |

---

## 3. Results

Unless stated otherwise, LLM numbers are from the `gpt-4.1-mini` run. Each configuration was run **once**; on the
held-out suite one clause is worth 0.026 accuracy, so differences below ~0.05 are within noise.

### 3.1 Main result: generalisation

| Configuration | Accuracy | Macro-F1 | Finding F1 | Evidence recall (line) | Citation precision | LLM calls |
| --- | --- | --- | --- | --- | --- | --- |
| Deterministic, development | 0.966 | 0.981 | 0.939 | 0.971 | – | 0 |
| Deterministic, **held-out** | 0.359 | 0.307 | 0.353 | 0.875 | – | 0 |
| **Agentic, development** | 0.966 | 0.958 | 0.954 | 0.942 | 1.000 | 317 |
| **Agentic, held-out** | **0.821** | **0.748** | 0.588 | 0.885 | **1.000** | 179 |

| Configuration | Accuracy dev → held-out | Δ | Retention |
| --- | --- | --- | --- |
| Deterministic | 0.966 → 0.359 | −0.607 | 0.372 |
| Agentic | 0.966 → 0.821 | −0.146 | **0.849** |

The deterministic baseline is excellent on the data it was tuned on and **collapses** on the new application: its keyword
patterns do not recognise `journal` as logging, `overturn` as human override or `SYSTEM_CARD.md` as a model card, so it
marks 28% of the held-out clauses `insufficient_evidence` and wrongly scopes most GDPR clauses as not applicable. The
agentic system keeps **85% of its accuracy** and **never cites a line that does not exist** (citation precision 1.000).
Risk-tier accuracy is 1.000 for all four applications, and the prohibited `citizen_score` audit is correctly halted.

### 3.2 Orchestration ablations

| Configuration (held-out) | Accuracy | Macro-F1 | Finding P / R | Finding F1 | Evidence recall | Citation precision | Hallucination | LLM calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Full agentic | 0.821 | 0.748 | 0.500 / 0.714 | 0.588 | 0.885 | 1.000 | 0.000 | 179 |
| Pipeline (no investigator loop) | **0.897** | 0.650 | 0.714 / 0.714 | **0.714** | **0.933** | 0.978 | 0.022 | **78** |
| Without Critic | 0.872 | **0.789** | 0.600 / 0.857 | 0.706 | 0.929 | 0.978 | 0.022 | 150 |

- **The investigator loop is not a clear win.** The single-pass pipeline is more accurate (0.897 vs 0.821) at less than
  half the cost, but has lower macro-F1 (0.650): it is good on the frequent `compliant` class and weaker on rare statuses.
  The same pattern appears with Gemini (§3.6), so it is not model-specific.
- **The Critic lowers accuracy on this application.** Removing it raises accuracy (+0.051) and macro-F1 (+0.041). The raw
  transcripts show why (§3.7): the Critic turned four *correct* `compliant` verdicts into wrong ones and fixed none.
- The full system is the only configuration with **zero hallucinated citations**; the verifier + Critic loop does
  filter weak citations, at the price of accuracy.

### 3.3 Advanced techniques: Hybrid RAG, knowledge graph, DSPy

Three techniques were added on top of the auditor, each switchable without changing anything else.

**Hybrid RAG** (BM25 + dense `BAAI/bge-small-en-v1.5`, reciprocal rank fusion, optional `bge-reranker-base`), measured as
retrieval of the gold evidence:

| Suite | Retriever | Queries | Hit@1 | Hit@5 | MRR@10 |
| --- | --- | --- | --- | --- | --- |
| development | BM25 (default) | 77 | 0.390 | 0.714 | 0.531 |
| development | dense | 77 | 0.299 | 0.675 | 0.460 |
| development | **hybrid (RRF)** | 77 | 0.390 | **0.753** | **0.548** |
| development | hybrid + rerank | 77 | 0.312 | 0.688 | 0.482 |
| held-out | **BM25 (default)** | 36 | 0.278 | **0.667** | 0.420 |
| held-out | dense | 36 | 0.278 | 0.500 | 0.370 |
| held-out | hybrid (RRF) | 36 | 0.306 | 0.583 | **0.437** |
| held-out | hybrid + rerank | 36 | 0.333 | 0.528 | 0.434 |

Dense retrieval helps on paraphrases in the development suite but **hurts on the held-out application**, where exact
identifiers (`retention_in_days`, `public_network_access_enabled`) matter more.

**Knowledge graph** (networkx; files, IaC resources, rules, requirements; `depends_on` links between Terraform resources).
It lets the investigator follow, for example, `azurerm_postgresql_flexible_server.applications` to its
`firewall_rule.anywhere` (0.0.0.0–255.255.255.255) in `deploy/terraform/main.tf:72-77`.

<p align="center"><img src="assets/assignment3_knowledge_graph.png" alt="Knowledge graph of the TalentRank x EU AI Act audit" width="850"></p>

**DSPy** (MIPROv2, instruction-only optimisation of the Compliance Judge on 28 training decisions):

| Validation decisions (20) | Hand-written guidance | DSPy-optimized guidance |
| --- | --- | --- |
| DSPy program metric | 0.900 | **0.950** |
| Agent's judge, status accuracy (same evidence) | 0.850 | 0.850 |

**End-to-end ablation on the held-out suite:**

| Configuration | Accuracy | Macro-F1 | Finding P / R | Finding F1 | Evidence recall | Citation precision | LLM calls |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Full agentic (reference) | 0.821 | **0.748** | 0.500 / 0.714 | 0.588 | 0.885 | 1.000 | 179 |
| + Hybrid RAG | 0.769 | 0.592 | 0.500 / 0.857 | 0.632 | 0.917 | 1.000 | 171 |
| + Knowledge graph | **0.846** | 0.629 | 0.583 / **1.000** | **0.737** | 0.889 | 0.979 | 168 |
| + DSPy judge | 0.795 | 0.517 | 0.500 / 0.714 | 0.588 | 0.846 | 1.000 | 174 |
| + all three | 0.821 | 0.614 | 0.538 / **1.000** | 0.700 | **0.923** | 0.980 | 176 |

None of the techniques improves every metric. The **knowledge graph is the most useful**: it finds every planted violation
(finding recall 1.000) by linking a database to its firewall rule. Hybrid RAG and DSPy do not transfer their isolated gains
to the end-to-end audit.

### 3.4 Robustness to semantics-preserving perturbations

Four perturbations that must not change any verdict: five comment lines at the top of every file (`line_shift`),
irrelevant files added (`distractors`), directories renamed (`renamed_dirs`), policy clauses reordered (`policy_reorder`).

| Perturbation (held-out, agentic) | Accuracy (Δ) | Macro-F1 (Δ) | Consistency | Changed verdicts | Findings lost |
| --- | --- | --- | --- | --- | --- |
| `line_shift` | 0.872 (+0.051) | 0.632 (−0.116) | 0.821 | 7 / 39 | 0 |
| `distractors` | 0.846 (+0.026) | 0.627 (−0.121) | 0.795 | 8 / 39 | 0 |
| `renamed_dirs` | 0.846 (+0.026) | 0.616 (−0.132) | 0.821 | 7 / 39 | 0 |
| `policy_reorder` | 0.795 (−0.026) | 0.591 (−0.157) | 0.821 | 7 / 39 | 0 |

| Suite / configuration | Mean consistency | Worst-case accuracy (clean) | Findings lost |
| --- | --- | --- | --- |
| development / deterministic | 0.994 | 0.941 (0.966) | 2 (`renamed_dirs`) |
| held-out / deterministic | 1.000 | 0.359 (0.359) | 0 |
| held-out / **agentic** | **0.814** | **0.795 (0.821)** | **0** |

Accuracy stays within ±0.05, but about **one verdict in five changes**, in both directions. The same few clauses flip
repeatedly (EU AI Act Art. 10(2)(a), 12(1), 13(2), 15(5); GDPR Art. 25(1), 32(1)(b)): it is model variance on borderline
clauses rather than a systematic weakness, and **no violation found on the clean input was lost**. The deterministic
system is stable by construction, except when directories are renamed, because its rules depend on file locations.

### 3.5 Out-of-domain check on real code (LLM-SAST)

The checklist rules were run on 631 infrastructure files from 461 public repositories (LLM-SAST test split; labels from a
teacher model).

| Rule | Files | Teacher findings | Precision | Recall | F1 |
| --- | --- | --- | --- | --- | --- |
| `rego.docker_non_root` | 231 | 167 | 0.84 | 0.98 | **0.90** |
| `rego.k8s_non_root` | 94 | 25 | 0.73 | 0.64 | 0.68 |
| `rego.tls_in_transit` | 225 | 20 | 0.83 | 0.25 | 0.38 |
| `rego.no_open_ingress` | 131 | 11 | 1.00 | 0.09 | 0.17 |
| `yaml.no_hardcoded_secrets` | 631 | 74 | 0.00 | 0.00 | 0.00 |
| **all rules (micro)** | 1,705 file × rule pairs | 309 | **0.82** | **0.61** | **0.70** |

| Domain | Precision | Recall | F1 |
| --- | --- | --- | --- |
| In domain (TalentRank, HelpBot checklist controls) | 1.00 | 1.00 | 1.00 |
| Out of domain (LLM-SAST, 631 files) | 0.82 | 0.61 | 0.70 |

Precision transfers well; recall is limited by the **rule catalog**, not by the agents: for most Terraform rules only
11–36% of the teacher's findings are even expressible by the rule, and the secret detector misses all 74 teacher findings.

### 3.6 Model comparison: GPT-4.1-mini vs Gemini 3.5 Flash-Lite

Same auditor, dataset, rules and metrics; only the model behind the six agents changes. The deterministic results are
identical in both notebooks, confirming both runs use the same system.

| Configuration (held-out) | Model | Accuracy | Macro-F1 | Finding P / R | Finding F1 | Evidence recall | Citation precision | LLM calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Full agentic | GPT-4.1-mini | 0.821 | **0.748** | 0.500 / 0.714 | 0.588 | 0.885 | 1.000 | 179 |
| Full agentic | Gemini 3.5 Flash-Lite | **0.872** | 0.692 | 0.600 / 0.857 | **0.706** | **0.900** | 1.000 | 164 |
| Pipeline | GPT-4.1-mini | 0.897 | 0.650 | 0.714 / 0.714 | 0.714 | **0.933** | 0.978 | 78 |
| Pipeline | Gemini 3.5 Flash-Lite | **0.923** | **0.707** | 0.778 / 1.000 | **0.875** | 0.871 | **1.000** | 77 |
| Without Critic | GPT-4.1-mini | 0.872 | **0.789** | 0.600 / 0.857 | 0.706 | **0.929** | 0.978 | 150 |
| Without Critic | Gemini 3.5 Flash-Lite | **0.923** | 0.722 | 0.778 / 1.000 | **0.875** | 0.906 | **1.000** | 133 |

| Aspect | GPT-4.1-mini | Gemini 3.5 Flash-Lite |
| --- | --- | --- |
| Accuracy per policy (full agentic): EU AI Act / GDPR / Northwind | 0.778 / 0.818 / 0.900 | 0.833 / 0.818 / 1.000 |
| Errors of the full system (of 39) | 7 | 5 |
| Real violations / gaps missed | 2 (Art. 15(5), GDPR 32(1)(b)) | 1 (GDPR 30(1)) |
| Invalid replies, EU AI Act held-out audit | 34 of 90 calls; investigator fell back to seed search 14× | 0 of 84 calls |
| Tokens, EU AI Act held-out audit | 110.2k prompt + 7.9k completion | 80.6k prompt + 8.5k completion |
| Hallucination rate (agentic / pipeline / no Critic) | 0.000 / 0.022 / 0.022 | 0.000 in every run |
| Wall-clock, full agentic run | 257 s | 953 s (free-tier limit of 14 req/min) |

Gemini is the better agent on this suite (+0.03 to +0.05 accuracy, +0.12 to +0.17 finding F1 in every configuration).
The main reason is **structured-output reliability**: many GPT-4.1-mini investigator actions failed schema validation
(missing required fields), so its ReAct loop often degraded to the deterministic seed search, while Gemini followed the
schema on the first try and actually chose 2–3 tool calls per requirement. GPT-4.1-mini keeps a higher macro-F1 in two
configurations, because macro-F1 weights the rare `gap` / `insufficient_evidence` classes as much as `compliant`.

### 3.7 Error analysis on the held-out application

| Clause | Expected | GPT-4.1-mini | Gemini 3.5 Flash-Lite | Cause |
| --- | --- | --- | --- | --- |
| EU AI Act Art. 11(1) | compliant | gap ✘ | non_compliant ✘ (judge: compliant → non_compliant after Critic) | documentation read too strictly |
| EU AI Act Art. 12(1) | compliant | gap ✘ | gap ✘ | record-keeping evidence (gold: `app/journal.py`) not accepted as sufficient |
| EU AI Act Art. 13(2) | compliant | non_compliant ✘ | non_compliant ✘ (judge: compliant → non_compliant after Critic) | documentation read too strictly |
| EU AI Act Art. 15(5) | non_compliant | compliant ✘ | non_compliant ✔ | GPT cited the storage account (`public_network_access_enabled = false`); Gemini cited the public PostgreSQL server |
| GDPR Art. 25(1) | compliant (or insufficient) | insufficient ✔ | gap ✘ | borderline |
| GDPR Art. 30(1) | gap | gap ✔ | compliant ✘ | missed gap (Gemini's only missed finding) |
| GDPR Art. 32(1)(a) | compliant (or insufficient) | non_compliant ✘ (judge: compliant → non_compliant after Critic) | compliant ✔ | Critic |
| GDPR Art. 32(1)(b) | non_compliant | compliant ✘ | non_compliant ✔ | same storage-vs-database confusion as Art. 15(5) |
| Northwind MRM-06 | compliant | non_compliant ✘ (judge: compliant → non_compliant after Critic) | compliant ✔ | Critic |

Two error mechanisms dominate:

1. **The Critic is stricter than the ground truth.** In four cases (Gemini: Art. 11(1), 13(2); GPT: GDPR 32(1)(a), MRM-06)
   the judge first answered correctly (`compliant`), the Critic objected that the cited lines did not fully prove the
   requirement, and the re-investigated judge flipped to `non_compliant`. The Critic fixed no wrong verdict.
2. **Three documentation clauses (Art. 11(1), 12(1), 13(2)) fail with both models** — the held-out documentation uses
   different vocabulary, and both judge and Critic read it strictly. These are the same clauses that flip under
   perturbation (§3.4).

The full per-requirement verdict tables, the exact prompts and the raw JSON replies of both models are in
[`Experiment3_Summary.md` §4.1](../Assignment%203/notebooks/experiments_success/Experiment3_Summary.md) and
[`Experiment3_Example_Reports.md`](../Assignment%203/notebooks/experiments_success/Experiment3_Example_Reports.md).

### 3.8 Per-audit results and generated reports

| Application | Policy | Clauses | Accuracy (agentic, GPT-4.1-mini) |
| --- | --- | --- | --- |
| hr_screening | EU AI Act / GDPR / internal / checklist | 18 / 11 / 14 / 7 | 0.944 / 0.818 / 1.000 / 1.000 |
| support_chatbot | EU AI Act / GDPR / internal / checklist | 18 / 11 / 14 / 7 | 1.000 / 1.000 / 0.929 / 1.000 |
| citizen_score | EU AI Act | 18 | 1.000 (audit halted, prohibited practice) |
| **credit_scoring (held-out)** | EU AI Act / GDPR / Northwind | 18 / 11 / 10 | 0.778 / 0.818 / 0.900 |

**Step-by-step demo** (TalentRank × four internal-policy requirements): both models classify the system as **high risk**
(Annex III 4(a), with a verified citation) and are correct on all four requirements — RAI-01 compliant, RAI-02
non-compliant (decided by `rego.log_retention`), RAI-03 non-compliant (`api.py:20` "Rejections are final … no recruiter
review"), RAI-04 non-compliant (GPT, citing `docs/architecture.md:17-18` "There is no manual switch …") or gap (Gemini,
accepted). GPT-4.1-mini used 22 calls (9 invalid); Gemini used 17 calls (none invalid).

Example of a requirement decided by the agents (HelpBot, RAI-05 "tell users they are interacting with an AI system"):

> ✅ **compliant**, LLM judge (rule `nl.ai_interaction_disclosure`), confidence 0.90
> **Evidence:** `src/helpbot/templates/chat.html:3-6` — `<p class="ai-disclosure"> You are chatting with HelpBot, an AI assistant. …`
> **Path:** Rule Mapper (2 rules) → Rule Engine (`yaml.ai_disclosure_ui` passes, judge decides) → Investigator (4 tool calls, 2 chosen by the agent) → Judge → Citation Verifier (accepted) → Critic (supported)

Checklist audits are decided entirely by the rule engine with exact violation lines, e.g. TalentRank
`config/settings.py:6` `EMAIL_API_KEY = "tr_live_…"` (SEC-05) and `infra/main.tf:68` `cidr_blocks = ["0.0.0.0/0"]` (SEC-03).
Sample reports: [`evaluation/results/`](../Assignment%203/evaluation/results).

---

## 4. Key Observations

1. **Generalisation is the main gain of the agentic design.** The deterministic baseline drops from 0.966 to 0.359 on an
   unseen application; the agentic system holds 0.821 (GPT-4.1-mini) to 0.872 (Gemini). This mirrors Experiment 1, where
   learned behaviour transferred to the GCP holdout while handcrafted signals would not.
2. **Grounding works.** Citation precision is 1.000 for the full system with both models: the verifier rejects or
   relocates every unsupported quote, so a verdict is always traceable to a real `file:line` or a documented search.
   Compared to Experiment 2 (275 / 300 `insufficient_evidence`), only 2.6% of held-out clauses end as insufficient evidence.
3. **More agency is not automatically better.** The single-pass pipeline (78 calls) is as accurate or more accurate than
   the full loop (179 calls) with both models, and the Critic, designed to prevent false passes, mostly turns correct
   `compliant` verdicts into false violations. The evaluator–optimizer loop needs calibration against the ground truth
   before it pays off.
4. **Structured-output reliability matters more than model size/brand.** The cheaper Gemini Flash-Lite beat GPT-4.1-mini
   because its tool-call JSON was always valid, so the ReAct loop actually ran.
5. **Advanced retrieval is not a free lunch.** Dense/hybrid retrieval helps paraphrases in-domain but loses exact
   identifiers out-of-domain; the knowledge graph is the one addition that improves finding recall (1.000) by following
   resource dependencies.
6. **The rule catalog bounds real-world recall.** On LLM-SAST, precision transfers (0.82) but recall (0.61) is limited by
   what the rules can express — a coverage problem, not an agent problem.

---

## 5. Progress Across the Three Experiments

| | Experiment 1 | Experiment 2 | Experiment 3 |
| --- | --- | --- | --- |
| Approach | Qwen3-4B + LoRA on KICS IaC rules | fixed 4-stage RAG pipeline | LangGraph agentic orchestration + deterministic rules |
| Input | single IaC snippet × rule | EU AI Act / GDPR obligations × 292 unrelated repos | policy × one application repository |
| Output | verdict + line | verdict + citation | full audit report (traceability matrix, findings, review queue, audit trail) |
| Headline result | macro-F1 0.80 in-domain / 0.82 OOD | 275 / 300 insufficient evidence | accuracy 0.82–0.87 held-out, citation precision 1.000 |
| Hallucinated citations | 1.4% / 4.9% | guarded by file-level check | 0.0% (full system) |

---

## 6. Limitations

- The applications and ground truth were written by the authors; the deterministic baseline was tuned on the development
  suite, so development numbers are optimistic. The held-out suite (one application, 39 clauses) is the fair comparison,
  but it is small.
- One run per configuration: differences of one or two clauses cannot be separated from noise (robustness shows ~20%
  verdict variation on borderline clauses).
- The Gemini comparison covers only the held-out suite and the demo, with a different decoding setup (minimal thinking,
  no temperature control); its wall-clock time is set by the free-tier rate limit.
- LLM-SAST labels come from a teacher model, and the checklist covers only a few of its categories.
- Runs with other models (Qwen3 on Ollama, Gemma 4, GLM-4.7-Flash, Gemini 3.1) use the same notebooks and metrics but are
  not part of the reported comparison.
- This is a research prototype, not legal advice: borderline verdicts and the human-review queue need a qualified reviewer.

---

## 7. Reproducibility

```powershell
cd "Assignment 3"
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\compliance-auditor setup-opa
# deterministic baseline + LLM runs (default model: ollama:qwen3:4b-instruct)
.\evaluation\run_experiments.ps1
```

- Kaggle: `python notebooks/build_kaggle_dataset.py` builds the dataset `compliance-auditor-exp3`; run
  `Experiment3_Azure_Full_Kaggle.ipynb` (GPT-4.1-mini) or `Experiment3_Gemini_Lean_Kaggle.ipynb` (Gemini) with a GPU and
  Internet on. Executed copies: [`notebooks/experiments_success/`](../Assignment%203/notebooks/experiments_success).
- Offline (deterministic) results committed to the repository:
  [`dev_offline`](../Assignment%203/evaluation/results/dev_offline/metrics.md) and
  [`heldout_offline`](../Assignment%203/evaluation/results/heldout_offline/metrics.md).
