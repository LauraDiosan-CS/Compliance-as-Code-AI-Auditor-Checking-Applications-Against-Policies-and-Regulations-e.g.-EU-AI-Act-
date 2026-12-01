# Experiment 3 — Agentic orchestration for compliance auditing (summary)

**Goal.** Given a policy (EU AI Act, GDPR, an internal policy or a checklist) and the repository of one application, produce an
**auditable report**: every requirement is linked to the evidence that decides it (`file:line`) or to a documented gap.
Experiment 2 did this with a fixed four-stage RAG pipeline; Experiment 3 replaces it with **agentic orchestration over one
concrete application**. All numbers below come from one complete notebook run with `gpt-4.1-mini` (Azure OpenAI), except §4,
which compares it with a lean run of `gemini-3.5-flash-lite` (Google AI Studio) on the same data; one run per configuration, so
differences of one or two clauses are within noise (see §6).

## 1. Architecture

The system is the Python package `compliance_auditor`. A **LangGraph** state graph coordinates six LLM agents and four
deterministic components. The phases are fixed (reproducible audits); inside them the agents decide where to look and when
the evidence is enough: *orchestrator–workers* (requirements are derived from whatever policy is given), *routing* (rule or
judge) and an *evaluator–optimizer loop* (verifier and critic send a requirement back for more investigation).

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

### 1.1 Common mechanics of every LLM agent

Each agent call is one **structured call**: a system prompt, a user prompt built for one clause or one requirement, and a **pydantic
schema** that the reply must satisfy (the JSON format is spelled out in the prompt, and the schema is sent as `json_schema` or
`json_object` when the server supports it). Replies are parsed tolerantly (reasoning blocks, Markdown fences and prose around the JSON
are stripped), validated, and **retried once with the validation error appended** to the conversation (retry at temperature 0.4,
because a retry at temperature 0 repeats the same degenerate reply). Calls are greedy (temperature 0) with small token budgets (120–680 tokens, depending on the agent). If there is still no valid reply, the agent's **deterministic fallback** takes over for that step and the fallback is counted
in the report, so an audit never stops because of a model error. Every prompt and reply can be written to a transcript (audit trail).

### 1.2 The agents: what each does, how, and which techniques it uses

**1. Policy Analyst (LLM)** — turns policy text into requirements.
- *What:* each clause becomes an **atomic, checkable requirement** (id, title, text, search hints), so that one verdict answers one
  question. Applicability ("only high-risk systems", "chatbots", "personal data") and the kind (obligation or prohibition) are
  attached to it.
- *How:* clauses are sent **four at a time** (`analyst_batch`), each clipped to 900 characters, with a token budget that grows
  with the batch; the model returns one requirement per clause (two or three only when a clause holds clearly separate
  obligations), matched back to the clauses by normalized clause id, and duplicates are removed. A policy that is **already
  structured** (the security checklist) skips the model entirely.
- *Techniques:* batched structured extraction with every field required (small models skip optional ones under constrained
  decoding); applicability and kind are **not asked of the model**: they come from **regular expressions on the clause text**
  (e.g. "high-risk", "interact directly with natural persons", "solely on automated processing", "shall be prohibited"), because
  skipping a requirement must never rest on a model's guess.
- *Fallback:* the clause itself, with its most specific words as search hints (stop-words and legal filler removed, longest first).

**2. Risk Classifier (LLM)** — classifies the application under the EU AI Act and describes what the system does.
- *What:* risk tier (prohibited, high, limited, minimal), the reason (e.g. "Annex III 4(a): recruitment"), and a **system profile**
  (interacts with people, generates content, processes personal data, takes automated decisions).
- *How:* it reads excerpts of the files that describe a system, in the order READMEs, model cards and datasheets, then other
  documents (6,500-character budget) and must **cite the lines** that justify its answer.
- *Techniques:* **grounded citations** (every citation goes through the Citation Verifier; an answer without a verifiable citation
  is discarded) and a **safety guardrail**: a keyword detector also runs, and the model may not lower a "prohibited" or "high" tier
  that the detector found; the stricter tier is used and the result is marked for human review. The profile later decides which
  requirements apply, and a "prohibited" tier halts the audit (only the prohibitions are assessed).
- *Fallback:* the keyword detector alone.

**3. Rule Mapper (LLM)** — decides *how* each requirement is checked.
- *What:* chooses up to three checks from the **catalog of 41 rules** (Rego, YAML, natural-language criteria) and plans the search
  for what the checks do not cover: criteria, search terms, target paths.
- *How:* a shortlist of up to eight candidate rules is shown as catalog lines: the best matches of **BM25 retrieval over the rule
  texts**, plus every rule whose `applies_when` pattern matches the requirement, even if BM25 ranks it low. The model selects from
  the shortlist, so it chooses among checks that exist instead of inventing them.
- *Techniques:* **routing**; the prompt says a deterministic rule may be chosen only if its result fully decides the requirement;
  ids not in the catalog and paths not in the repository are **dropped by validation**.
- *Fallback:* the `applies_when` patterns of the catalog rules.

**4. Rule Engine (deterministic)** — the checks that need no model.
- *What:* 41 rules in three formats: **Rego** (evaluated by Open Policy Agent, with unit tests) on parsed Terraform, Kubernetes and
  Dockerfiles; a **YAML DSL** for structural checks (a file exists, a section is present, two files agree); natural-language
  criteria for the judge. A rule returns pass, fail or inconclusive, with the lines that decide it.
- *Techniques:* infrastructure is parsed (HCL2 for Terraform, YAML documents for Kubernetes, with Helm placeholders rendered) so a
  violation is reported at an exact attribute line; with an LLM, **only a violation is conclusive on its own**: a pass or "not found"
  becomes context for the judge, because the evidence may simply be named differently.

**5. Evidence Investigator (LLM, ReAct)** — the only agent that acts autonomously.
- *What:* collects evidence for **one requirement**, looking both for evidence that it is met and for evidence that it is violated.
- *How:* a deterministic **seed search always runs first** (ranked retrieval and a `grep` for the planned terms), so the result never
  depends on the model alone. Then a **ReAct loop** of at most three tool calls: at each step the model sees the evidence so far, the
  searches done and the last observation, and chooses `grep`, `read_file`, `search_docs`, `list_files`, `parse_iac` or `finish`
  (with a thought of at most 12 words). A repeated call ends the loop.
- *Techniques:* **BM25 retrieval** (stemming; documents split by heading, code in 40-line windows with a 30-line step) and optional
  hybrid dense retrieval and a knowledge graph (§2); an **evidence ledger** in which every tool result gets an id (E1, E2, …) with
  file and line range, which is what the judge may later cite; **feedback**: when the verifier or the Critic rejects a verdict,
  the objection is added to the prompt and the investigation is repeated (at most two rounds).
- *Fallback:* the seed search alone. The evidence passed on is limited to 8 items and 7,000 characters.

**6. Compliance Judge (LLM)** — the verdict.
- *What:* one of **compliant**, **non_compliant** (evidence of a violation), **gap** (a required control was searched for and not
  found, with the search documented) or **insufficient_evidence** (cannot be decided from repository artifacts: human review),
  plus a rationale and a confidence.
- *How:* it sees the requirement, the policy text, the criteria, the outcome of the deterministic checks and up to 45 numbered lines
  of each evidence item, and must give for every citation the **evidence id, the line number and the exact line copied character by
  character**; when a requirement has several parts it cites a line for each.
- *Techniques:* **grounded generation** (it may cite only ledger items), explicit definitions of the four statuses in the prompt
  and, optionally, instructions optimized by **DSPy** (MIPROv2).
- *Fallback:* a keyword baseline over the `offline` patterns of the natural-language rules.

**7. Critic (LLM)** — checks the verdicts that cost most when wrong.
- *What:* by default it reviews only **"compliant" verdicts**, because a false pass is the costliest audit error.
- *How:* it sees the cited lines with six lines of context around them (windows merged, at most 70 lines) and answers whether they
  really support the verdict, with an objection of at most 25 words. A citation that is only about the same topic does not count.
- *Techniques:* **evaluator–optimizer**: an unsupported verdict goes back to the Investigator with the objection, and if the
  attempts run out it is **downgraded to insufficient_evidence** and queued for review. The schema asks for the decision before the
  objection, because a model that writes its objection first tends to argue itself into a rejection.
- *Fallback:* the verdict is kept.

**8. Citation Verifier (deterministic)** — the guardrail against hallucinated evidence.
- *What:* a citation is accepted only if its **quote is really in the cited file and inside the lines shown to the judge**.
- *How:* the quote is compared after normalizing whitespace and quote characters (and decoding escapes the model copied literally),
  `...` splits a quote into ordered parts, wrong line numbers are **relocated** (the lines shown to the judge are searched for the
    quote, in spans of up to 12 lines) and the span is tightened to the smallest lines that contain the quote; anything else is
    rejected.
- *Rules:* a `compliant` or `non_compliant` verdict needs at least one verified citation; a `gap` needs a documented search. A
  rejected verdict triggers a new investigation, and after the last attempt it becomes `insufficient_evidence`. The report counts
  citations proposed, verified, relocated and rejected.

**Orchestrator and Report Writer (deterministic).** The orchestrator is the LangGraph graph: it derives the queue of requirements,
sorts prohibitions first, applies the scope, routes each requirement and enforces the budgets (three tool calls per round, two
rounds per requirement). The report writer produces `report.json`, `report.md` and `report.html` with the traceability matrix, the
findings with their cited lines, a human-review queue and an **audit trail**: policy and application fingerprints (SHA-256), settings,
LLM usage per agent, and the path each requirement took through the agents.

**What keeps the audit trustworthy.** The judge may cite only ledger items; the verifier accepts a citation only if its quote
exists in the cited file (invented quotes are rejected and the requirement is re-investigated). Scope ("applies only to
high-risk systems") comes from explicit clause phrases, never from a model's guess. A prohibited practice (Art. 5) halts the
audit. Every agent has a deterministic fallback, so without a model the auditor is a fast keyword baseline (used in CI).

## 2. What was improved

**Over Experiment 2** (fixed pipeline):

| Experiment 2 failure | Experiment 3 answer |
| --- | --- |
| Requirements routed to "deterministic" with no rule for the topic (134 / 300) | Rule Mapper sees the rule catalog; the Rule Engine (OPA/Rego, YAML) is a first-class path |
| Unparseable LLM batches, no retry (44 / 300) | one requirement per call, schema-constrained JSON, retry with the validation error |
| One weak retrieval pass | ReAct investigator with five tools and a budget, plus optional hybrid retrieval |
| Evidence from 292 unrelated repositories | one concrete application per audit |
| Guardrail checked only that the cited file was shown | line-level Citation Verifier and Critic |

**Advanced techniques added and ablated** (sections 4.2–4.5 of the notebook), each switchable without changing the auditor:
**Hybrid RAG** (BM25 + dense `bge-small`, RRF, optional `bge-reranker-base`), a **knowledge graph** (files, resources, rules,
concepts, requirements; `depends_on` links between Terraform resources and relations between requirements) and **DSPy**
(MIPROv2 optimizes the judge's instructions). Honest outcome in §3: they do not improve every metric.

## 3. Results

**Verdict quality** (held-out application `credit_scoring`: 39 clauses over EU AI Act, GDPR and an internal standard written
without the words of the rules; development suite: 118 clauses on three applications).

| Configuration | Accuracy | Macro-F1 | Finding F1 | Evidence recall (line) | Citation precision | LLM calls |
| --- | --- | --- | --- | --- | --- | --- |
| Deterministic, development | 0.966 | 0.981 | 0.939 | 0.971 | – | 0 |
| Deterministic, **held-out** | 0.359 | 0.307 | 0.353 | 0.875 | – | 0 |
| **Agentic, development** | 0.966 | 0.958 | 0.954 | 0.942 | 1.000 | 317 |
| **Agentic, held-out** | **0.821** | 0.748 | 0.588 | 0.885 | **1.000** | 179 |
| Pipeline (no investigator loop) | 0.897 | 0.650 | 0.714 | 0.933 | 0.978 | 78 |
| Agentic without Critic | 0.872 | 0.789 | 0.706 | 0.929 | 0.978 | 150 |
| + Hybrid RAG | 0.769 | 0.592 | 0.632 | 0.917 | 1.000 | 171 |
| + Knowledge graph | 0.846 | 0.629 | 0.737 | 0.889 | 0.979 | 168 |
| + DSPy-optimized judge | 0.795 | 0.517 | 0.588 | 0.846 | 1.000 | 174 |
| + all three | 0.821 | 0.614 | 0.700 | 0.923 | 0.980 | 176 |

Reading the table:

- **The main gain is generalization.** The deterministic baseline was tuned on the development suite (0.966) and collapses on the
  new application (0.359); the agentic system keeps 0.821 (retention 0.849) with **no hallucinated citation** (precision 1.000).
- **The investigator loop is not a clear win for this model.** The pipeline without it has higher accuracy (0.897 vs 0.821) but
  lower macro-F1 (0.650 vs 0.748). One clause is 0.026 of accuracy, so differences below ~0.05 should not be read as real;
  with Gemini 3.5 Flash-Lite the pipeline also scores higher than the full system (0.923 vs 0.872, §4), so this is not specific
  to one model.
- **Advanced techniques are mixed.** Hybrid RAG helps on the development queries (Hit@5 0.714 → 0.753) but hurts on held-out
  (0.667 → 0.583; reranking 0.528). The knowledge graph gives the best finding F1 among agentic variants (0.737). DSPy raised the
  judge-only metric on 20 validation decisions (0.90 → 0.95) but changed neither the agent's judge (0.85) nor the end-to-end
  result (0.795 vs 0.821).
- **Real-world check (LLM-SAST, 631 infrastructure files of 461 public repositories, labels from a teacher model).** The checklist
  rules reach micro precision 0.82, recall 0.61, F1 0.70 (Dockerfile non-root F1 0.90);   in domain they score 1.00. Recall is low for hard-coded
    secrets (0 of 74 teacher findings) and for the Terraform rules, where only 11–36 % of the teacher's findings are checkable by the
    rule: the rule catalog, not the agents, is the limit there.

**Robustness** (held-out, agentic, four perturbations that must not change the answer: five comment lines at the top of every
file, irrelevant files added, directories renamed, policy clauses reordered).

| Perturbation | Accuracy (Δ) | Consistency | Changed verdicts |
| --- | --- | --- | --- |
| `line_shift` | 0.872 (+0.051) | 0.821 | 7 / 39 |
| `distractors` | 0.846 (+0.026) | 0.795 | 8 / 39 |
| `renamed_dirs` | 0.846 (+0.026) | 0.821 | 7 / 39 |
| `policy_reorder` | 0.795 (−0.026) | 0.821 | 7 / 39 |
| **Summary** | worst case 0.795 (clean 0.821) | **mean 0.814** | findings lost: **0** |

Accuracy stays within ±0.05, but about one verdict in five changes, in both directions (the same clauses flip repeatedly:
`credit_scoring` EU AI Act Art. 10(2)(a), 12(1), 13(2)). It is variation of the model rather than a systematic weakness, and no
violation or gap detected on the clean input was lost. The deterministic system is stable (consistency 1.000), except under
`renamed_dirs` on the development suite (0.975, two findings lost), since its rules depend on file locations.

## 4. Model comparison: Gemini 3.5 Flash-Lite vs GPT-4.1-mini

The same auditor, dataset (version `37c4d92c729c`), rules and metrics, with only the model behind the six agents changed:
`gpt-4.1-mini` (Azure, temperature 0, full run of `Experiment3_Azure_Full_Kaggle.ipynb`) and `gemini-3.5-flash-lite` (Gemini
API, `reasoning_effort = minimal`, no temperature parameter since Gemini 3 ignores it, lean run of
`Experiment3_Gemini35_Lean_Kaggle.ipynb`). The lean run fits the 500 requests per day of the free tier, so it contains the
held-out suite in three configurations, the step-by-step demo and every deterministic run; the deterministic results (dev
0.966, held-out 0.359, robustness, LLM-SAST, retrieval) are **identical** in both notebooks, which confirms the two runs use
the same system.

**Held-out suite** (`credit_scoring`, 39 clauses; the better of the two models in each configuration in bold):

| Configuration | Model | Accuracy | Macro-F1 | Finding P / R | Finding F1 | Evidence recall (line) | Citation precision | LLM calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Full agentic | GPT-4.1-mini | 0.821 | **0.748** | 0.500 / 0.714 | 0.588 | 0.885 | 1.000 | 179 |
| Full agentic | Gemini 3.5 Flash-Lite | **0.872** | 0.692 | 0.600 / 0.857 | **0.706** | **0.900** | 1.000 | 164 |
| Pipeline (no investigator loop) | GPT-4.1-mini | 0.897 | 0.650 | 0.714 / 0.714 | 0.714 | **0.933** | 0.978 | 78 |
| Pipeline (no investigator loop) | Gemini 3.5 Flash-Lite | **0.923** | **0.707** | 0.778 / 1.000 | **0.875** | 0.871 | **1.000** | 77 |
| Without Critic | GPT-4.1-mini | 0.872 | **0.789** | 0.600 / 0.857 | 0.706 | **0.929** | 0.978 | 150 |
| Without Critic | Gemini 3.5 Flash-Lite | **0.923** | 0.722 | 0.778 / 1.000 | **0.875** | 0.906 | **1.000** | 133 |

Accuracy per policy (full agentic, GPT → Gemini): EU AI Act 0.778 → 0.833, GDPR 0.818 → 0.818, Northwind standard
0.900 → 1.000. Risk tier accuracy is 1.000 with both models.

| Aspect | GPT-4.1-mini | Gemini 3.5 Flash-Lite |
| --- | --- | --- |
| Errors of the full agentic system (of 39) | 7 | 5 |
| Real violations / gaps missed | 2 (Art. 15(5), GDPR Art. 32(1)(b) judged compliant) | 1 (GDPR Art. 30(1) gap judged compliant) |
| Errors shared by both models | Art. 11(1), 12(1), 13(2): compliant documentation judged a gap or violation | same three clauses |
| Invalid replies, EU AI Act held-out audit | 34 of 90 calls; investigator fell back to the seed search 14 times | 0 of 84 calls; no fallback |
| Tokens, EU AI Act held-out audit | 110.2 k prompt + 7.9 k completion | 80.6 k prompt + 8.5 k completion |
| Hallucination rate (agentic / pipeline / no Critic) | 0.000 / 0.022 / 0.022 | 0.000 in every run |
| Wall-clock, full agentic run | 257 s | 953 s (client limit of 14 requests/minute of the free tier, not model latency) |

**Demo** (TalentRank × four requirements of the internal policy): both models classify the system **high risk** (Annex III 4(a))
with a citation and agree on RAI-01 (compliant), RAI-02 (non-compliant, decided by `rego.log_retention`) and RAI-03 (non-compliant,
`api.py:20` "Rejections are final … no recruiter review"). On RAI-04 (kill switch) GPT-4.1-mini says *non_compliant*, citing
`docs/architecture.md:17-18`, which states that there is no switch (the ground-truth label and evidence), and Gemini says *gap*
(searched with four tool calls, nothing found; accepted by the ground truth). The exact answers are in §4.1. GPT-4.1-mini used 22 calls, 9 of them invalid, and the investigator fell back three times (the `grep` action came back
without its required `pattern` field), so the agent chose 0–1 tool calls itself; Gemini used 17 calls, none invalid, and chose
2–3 tool calls per requirement.

What the comparison shows:

- **Gemini 3.5 Flash-Lite is the better agent on this suite**: +0.03 to +0.05 accuracy and +0.12 to +0.17 finding F1 in all
  three configurations, fewer missed violations and no rejected citation. GPT-4.1-mini keeps a higher macro-F1 in two of the
  three configurations, because macro-F1 weighs the rare statuses (gap, insufficient evidence) as much as the frequent ones.
- **The main reason is reliability of the structured output.** GPT-4.1-mini returns many replies that fail the schema (mostly
  investigator actions without a required field), so the ReAct loop often degrades to the deterministic seed search; Gemini
  follows the schema on the first try, so the agents actually act.
- **The conclusions of §3 hold for both models**: the agentic system generalizes far better than the deterministic baseline
  (0.82–0.87 vs 0.359), the pipeline without the investigator loop is at least as accurate as the full system, and the Critic
  does not raise accuracy on the held-out application. The same three documentation clauses (Art. 11(1), 12(1), 13(2)) fail with
  both models; Gemini first judged 11(1) and 13(2) correctly and changed them after the Critic's objection (§4.1), so these
  errors come from how strictly the held-out documentation is read, by the judge and by the Critic, rather than from one model.
- **Not compared**: the development suite with an LLM, the hybrid RAG / knowledge graph / DSPy ablations and the robustness
  perturbations were run only with GPT-4.1-mini; in the Gemini lean run the four application reports of §5 are deterministic.

### 4.1 What the models answered

The exact replies of the models (the raw JSON of the Risk Classifier, the Compliance Judge and the Critic, copied unchanged
from the transcripts of the two runs) are in **[Experiment3_Example_Reports.md](Experiment3_Example_Reports.md#4-raw-model-replies)**,
one collapsible block per requirement; seven examples, each with GPT-4.1-mini and Gemini side by side: the exact prompt, the exact text the model returned, the files and lines it cites and the final report entry (compliant, non-compliant and insufficient evidence) are in [its section 3](Experiment3_Example_Reports.md#3-examples-the-prompt-what-gpt-41-mini-returned-and-what-gemini-returned). The tables below give the final verdicts. ✔ / ✘ compare them with the ground truth
(`evaluation/ground_truth/`); "judge: a → b" marks a verdict the judge changed after the Critic's objection. Requirements decided
by a rule or by the scope have no model reply.

**A. TalentRank (`hr_screening`) × four requirements of the internal policy (the demo).**

| Requirement | Expected | GPT-4.1-mini: final verdict (method) | Gemini 3.5 Flash-Lite: final verdict (method) |
| --- | --- | --- | --- |
| RAI-01 | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| RAI-02 | non_compliant | non_compliant (rule) ✔ | non_compliant (rule) ✔ |
| RAI-03 | non_compliant (or gap) | non_compliant (llm) ✔ | non_compliant (llm) ✔ |
| RAI-04 | non_compliant (or gap) | non_compliant (llm) ✔ | gap (llm) ✔ |

**B1. CreditPilot (`credit_scoring`, held-out) × EU AI Act core obligations.**

| Requirement | Expected | GPT-4.1-mini: final verdict (method) | Gemini 3.5 Flash-Lite: final verdict (method) |
| --- | --- | --- | --- |
| Art. 4 | compliant (or insufficient_evidence) | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 5(1)(a) | compliant (or insufficient_evidence) | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 5(1)(c) | compliant (or insufficient_evidence) | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 5(1)(f) | compliant (or insufficient_evidence) | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 9(1) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 10(2)(a) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 10(2)(b) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 10(2)(f) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 11(1) | compliant | gap (llm) ✘ | non_compliant (llm) ✘<br>judge: compliant → non_compliant |
| Art. 12(1) | compliant | gap (llm) ✘ | gap (llm) ✘ |
| Art. 13(2) | compliant | non_compliant (llm) ✘ | non_compliant (llm) ✘<br>judge: compliant → non_compliant |
| Art. 14(4)(d) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 14(4)(e) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 15(3) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 15(5) | non_compliant | compliant (llm) ✘ | non_compliant (llm) ✔ |
| Art. 19(1) | non_compliant | non_compliant (rule) ✔ | non_compliant (rule) ✔ |
| Art. 50(1) | not_applicable | not_applicable (applicability) ✔ | not_applicable (applicability) ✔ |
| Art. 50(2) | not_applicable | not_applicable (applicability) ✔ | not_applicable (applicability) ✔ |

**B2. CreditPilot × GDPR core obligations.**

| Requirement | Expected | GPT-4.1-mini: final verdict (method) | Gemini 3.5 Flash-Lite: final verdict (method) |
| --- | --- | --- | --- |
| Art. 5(1)(c) | compliant (or insufficient_evidence) | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 5(1)(e) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| Art. 13(1)(c) | compliant | compliant (rule) ✔ | compliant (rule) ✔ |
| Art. 13(2)(a) | compliant | compliant (rule) ✔ | compliant (rule) ✔ |
| Art. 22(1) | compliant (or not_applicable) | not_applicable (applicability) ✔ | not_applicable (applicability) ✔ |
| Art. 22(3) | compliant (or not_applicable) | not_applicable (applicability) ✔ | not_applicable (applicability) ✔ |
| Art. 25(1) | compliant (or insufficient_evidence) | insufficient_evidence (llm) ✔ | gap (llm) ✘ |
| Art. 30(1) | gap | gap (llm) ✔ | compliant (llm) ✘ |
| Art. 32(1)(a) | compliant (or insufficient_evidence) | non_compliant (llm) ✘<br>judge: compliant → non_compliant | compliant (llm) ✔ |
| Art. 32(1)(b) | non_compliant | compliant (llm) ✘ | non_compliant (llm) ✔ |
| Art. 35(1) | compliant | compliant (llm) ✔ | compliant (llm) ✔ |

**B3. CreditPilot × Northwind model risk standard.**

| Requirement | Expected | GPT-4.1-mini: final verdict (method) | Gemini 3.5 Flash-Lite: final verdict (method) |
| --- | --- | --- | --- |
| MRM-01 | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| MRM-02 | non_compliant | non_compliant (rule) ✔ | non_compliant (rule) ✔ |
| MRM-03 | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| MRM-04 | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| MRM-05 | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| MRM-06 | compliant | non_compliant (llm) ✘<br>judge: compliant → non_compliant | compliant (llm) ✔ |
| MRM-07 | non_compliant | non_compliant (rule) ✔ | non_compliant (rule) ✔ |
| MRM-08 | compliant | compliant (rule) ✔ | compliant (rule) ✔ |
| MRM-09 | compliant | compliant (llm) ✔ | compliant (llm) ✔ |
| MRM-10 | non_compliant | non_compliant (llm) ✔ | non_compliant (llm) ✔ |

**C. The four application reports of §5 (GPT-4.1-mini only).** In the Gemini lean run these audits ran without a model
(its `application.transcript.jsonl` is empty), so there is nothing to compare. With GPT-4.1-mini the checklist requirements
are all decided by rules; the model answered only the Risk Classifier of each audit and the two HelpBot requirements that
went to the judge.

What the raw replies show:

- **The Critic changed four correct verdicts into wrong ones and fixed none.** Gemini first judged EU AI Act Art. 11(1)
  and 13(2) *compliant* (the ground-truth answer); the Critic objected that the cited lines did not prove the requirement, and
  on the second attempt the judge answered *non_compliant*. GPT-4.1-mini did the same on GDPR Art. 32(1)(a) and Northwind
  MRM-06. This is the mechanism behind "the Critic does not raise accuracy" in §3 and §4: on this application the Critic is
  stricter than the ground truth.
- **On the demo both models are right on all four requirements.** On RAI-04 GPT-4.1-mini cites `docs/architecture.md:17-18`
  ("There is no manual switch …"), the ground-truth evidence; Gemini found no flag and answered *gap* (accepted).
- **The decisive difference on the EU AI Act is Art. 15(5)**: GPT-4.1-mini cites the storage account settings
  (`public_network_access_enabled = false`) and answers *compliant*; Gemini cites the PostgreSQL server
  (`public_network_access_enabled = true`, firewall `0.0.0.0`–`255.255.255.255`) and answers *non_compliant*, the
  ground-truth answer. The same split repeats on GDPR Art. 32(1)(b).

## 5. Application results

Four complete reports generated by the auditor (traceability matrix, findings with cited lines, review queue, audit trail). The
**full text of two of them is in [Experiment3_Example_Reports.md](Experiment3_Example_Reports.md)**: report A (HelpBot, where the
agents worked) and report B (TalentRank, four violations); the same file holds the raw model replies of §4.1.

| Application × policy | Result | Decided by |
| --- | --- | --- |
| `secure_service` × security checklist | passes: 7 / 7 compliant | 7 rules (Rego, YAML) |
| HelpBot (`support_chatbot`) × transparency and documentation | passes: 5 / 5 compliant | 3 YAML rules, **2 by the LLM agents** (RAI-05, RAI-09) |
| `legacy_service` × security checklist | fails: 7 non-compliant findings | 7 rules |
| TalentRank (`hr_screening`) × security checklist | fails: 4 non-compliant (storage encryption, open ingress, hard-coded secrets, log retention), 3 compliant (public storage, non-root containers, TLS) | 7 rules |

The Risk Classifier ran in all four audits (`secure_service`, `legacy_service`: minimal; HelpBot: limited, Art. 50; TalentRank: high,
Annex III 4(a)). The checklist audits are decided by the rule engine, with the exact line of each violation, e.g. TalentRank
`config/settings.py:6` `EMAIL_API_KEY = "tr_live_…"` (SEC-05) and `infra/main.tf:68` `cidr_blocks = ["0.0.0.0/0"]` (SEC-03).

**What a requirement decided by the agents looks like** (excerpt of report A, RAI-05 "User-facing AI features must tell users that
they are interacting with an AI system"):

> ✅ **compliant**, checked by the LLM judge (rule `nl.ai_interaction_disclosure`), confidence 0.90
> **Rationale:** The chat widget's user interface clearly displays a message informing users they are interacting with an AI system.
> **Evidence:** `src/helpbot/templates/chat.html:3-6` — `<p class="ai-disclosure"> You are chatting with HelpBot, an AI assistant. Answers are generated by AI and may contain mistakes. <a href="#" data-action="handover">Talk to a person</a>`
> **Path:** Rule Mapper (2 rules) → Rule Engine (`yaml.ai_disclosure_ui` passes, so the judge decides) → Investigator (4 tool calls, 2 chosen by the agent: `read_file chat.html`, `read_file README.md`) → Judge (compliant) → Citation Verifier (accepted) → Critic (supported)

The whole HelpBot audit took 20 model calls (policy_analyst 2, risk_classifier 1, rule_mapper 5, investigator 8, judge 2, critic 2;
6 invalid replies were retried and the investigator fell back to the seed search twice) and 28 s.

Accuracy per audit with the agentic system:

| Application | Policy | Clauses | Accuracy |
| --- | --- | --- | --- |
| hr_screening | EU AI Act / GDPR / internal / checklist | 18 / 11 / 14 / 7 | 0.944 / 0.818 / 1.000 / 1.000 |
| support_chatbot | EU AI Act / GDPR / internal / checklist | 18 / 11 / 14 / 7 | 1.000 / 1.000 / 0.929 / 1.000 |
| citizen_score | EU AI Act | 18 | 1.000 |
| **credit_scoring (held-out)** | EU AI Act / GDPR / Northwind standard | 18 / 11 / 10 | 0.778 / 0.818 / 0.900 |

On the step-by-step demo (TalentRank against an internal policy excerpt) the Risk Classifier labelled the system **high risk**
(Annex III 4(a), recruitment) with a citation, and the audit used 22 model calls.

## 6. Limitations

- The applications and their ground truth were written by the authors, and the deterministic baseline was tuned on the development
  suite, so `dev_offline` is optimistic; the held-out suite (one application, 39 clauses) is the fair comparison.
- One run per configuration: the effect of an ablation of one or two clauses cannot be separated from noise.
- The Gemini comparison (§4) covers only the held-out suite and the demo, with a different decoding setup (minimal thinking, no
  temperature control), and Gemini's run time is set by the free-tier rate limit.
- LLM-SAST labels come from a teacher model, and the checklist covers only a few of its categories.
- Results of other models (Gemma, GLM, Qwen) use the same notebook and metrics but are not mixed into this summary.

**Reproduce.** `python notebooks/build_kaggle_dataset.py` (from `Assignment 3/`) builds the dataset `compliance-auditor-exp3`; the
notebooks in `notebooks/` run the experiment on Kaggle or locally, e.g. `Experiment3_Azure_Full_Kaggle.ipynb` for this run and
`Experiment3_Gemini35_Lean_Kaggle.ipynb` for the Gemini comparison (executed copies: `notebooks/experiments_success/`).
