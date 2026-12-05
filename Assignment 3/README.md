# Compliance-as-Code AI Auditor

Checks whether an application complies with a policy or a regulation (EU AI Act, GDPR, internal policies,
checklists) and produces an **auditable compliance report** in which every requirement is linked to the evidence
that decides it (file and line) or to a documented gap.

```text
compliance-auditor audit --policy policies/eu_ai_act_core.md --app demo_apps/hr_screening --llm ollama:qwen3:4b-instruct
```

**Input:** a policy (regulatory text, internal policy or checklist) and the repository of the application
(source code, configuration, Terraform / Kubernetes / Dockerfiles, ADRs, model cards, datasheets, READMEs).
**Output:** `report.json` (complete, machine-readable, with the agent trace), `report.md` and `report.html`
(traceability matrix, findings with the cited lines, human review queue, audit trail).

## How it works: agentic orchestration

Six LLM agents are coordinated by a [LangGraph](https://github.com/langchain-ai/langgraph) state graph, next to
deterministic components. The phases are fixed (reproducible, explainable audits); inside them the agents decide
where to look, which tools to use and how to interpret what they find (*orchestrator–workers* with *routing* and an
*evaluator–optimizer* loop, in the terminology of Anthropic's "Building effective agents").

```mermaid
flowchart TD
    A([policy + application]) --> PA[Policy Analyst<br/>clauses → atomic requirements]
    PA --> RC[Risk Classifier<br/>EU AI Act tier + system profile]
    RC --> SC{scope<br/>applicable? prohibited?}
    SC -->|not applicable / audit halted| REC
    SC -->|next requirement| RM[Rule Mapper<br/>Rego / YAML / LLM rule + search plan]
    RM -->|deterministic rule| RE[Rule Engine<br/>OPA/Rego, YAML rules]
    RE -->|conclusive| VE
    RE -->|inconclusive| INV
    RM -->|needs interpretation| INV[Evidence Investigator<br/>ReAct over repository tools]
    INV --> JU[Compliance Judge<br/>verdict + line citations]
    JU --> VE{Citation Verifier<br/>quotes exist at file:line?}
    VE -->|rejected, attempts left| INV
    VE -->|LLM says compliant| CR{Critic<br/>do the lines support it?}
    CR -->|no, attempts left| INV
    CR -->|yes| REC
    VE -->|accepted| REC[record]
    REC --> SC
    SC -->|done| RW([Report Writer<br/>JSON / Markdown / HTML])
```

| # | Agent (LLM) | What it decides | Deterministic fallback |
| --- | --- | --- | --- |
| 1 | **Policy Analyst** | turns each clause into an atomic, testable requirement and search hints | the clause text and its keywords |
| 2 | **Risk Classifier** | EU AI Act risk tier (prohibited / high / limited / minimal) and the system profile, with citations | keyword detector over docs and code |
| 3 | **Rule Mapper** | which catalog rules verify the requirement; criteria, search terms and paths | `applies_when` patterns of the rules |
| 4 | **Evidence Investigator** | ReAct loop: next tool call (grep, read_file, search_docs, list_files, parse_iac) and which evidence matters | seed search only |
| 5 | **Compliance Judge** | compliant / non_compliant / gap / insufficient_evidence, with line citations | `offline` patterns of the natural-language rules |
| 6 | **Critic** | whether the cited lines support a "compliant" verdict | verdict kept |

Deterministic components: the **Orchestrator** (graph, budgets, routing), the **Rule Engine** (Open Policy Agent for
Rego rules on Terraform / Kubernetes / Dockerfiles, a YAML DSL for structural checks), the **Citation Verifier** and
the **Report Writer**. Design decisions that keep the audit trustworthy:

- **Grounded citations.** Every tool result is registered in an evidence ledger (E1, E2, ...). The judge may only cite
  ledger items; the verifier accepts a citation only if its quote is found in the cited file, inside the evidence the
  judge was shown (wrong line numbers are relocated, differences in whitespace or quote marks are tolerated, invented
  quotes are rejected and the requirement is re-investigated). The same check is applied to the Risk Classifier.
- **Conservative scope.** Whether a requirement applies (e.g. only to high-risk systems) comes from explicit scope
  phrases in the clause, never from a model's guess; a requirement is skipped only with a stated reason.
- **Statuses:** `compliant`, `non_compliant` (evidence of a violation), `gap` (a required control was searched for and
  not found — the search is documented), `insufficient_evidence` (cannot be decided from repository artifacts → human
  review), `not_applicable` (outside the system's scope), `not_assessed` (audit halted: prohibited practice).
- **Prohibited practices halt the audit.** If the system is classified under Art. 5 (e.g. social scoring), only the
  prohibitions are assessed and everything else is reported as not assessed.
- **No LLM required.** Every agent has a deterministic fallback; without a model the auditor runs as a fast keyword
  baseline (used in CI and as the evaluation baseline).

## Rules: three formats

All rules live in [`rules/`](rules) (41 rules) and are selected by the Rule Mapper or named explicitly by a checklist.

**Rego** (Open Policy Agent), evaluated on a normalized model of the infrastructure-as-code with line numbers —
e.g. [`rules/rego/log_retention.rego`](rules/rego/log_retention.rego):

```rego
results contains r if {
	some res in input.terraform.resources
	attribute := retention_attribute[res.type]
	days := object.get(res.attributes, attribute, 0)
	is_number(days)
	r := {"outcome": outcome(days), "msg": sprintf("%s keeps logs for %v days", [res.address, days]),
	      "file": res.file, "start_line": res.start_line, "end_line": res.end_line, "path": [attribute]}
}
```

**Structured YAML** checks (file exists, sections present, pattern present / absent, values equal across files) —
e.g. the model card must match the deployed version:

```yaml
- id: yaml.model_card_current
  type: yaml
  check:
    values_equal:
      left: {files: [MODEL_CARD.md], regex: "(?i)model version:\\s*(?P<value>[\\w.\\-]+)"}
      right: {files: ["config/*.yaml"], regex: "(?i)^\\s*version:\\s*(?P<value>[\\w.\\-]+)"}
```

**Natural-language rules** judged by the LLM on collected evidence, with citations — e.g. human override:

```yaml
- id: nl.human_override
  type: llm
  criteria: >-
    Compliant if code or documented procedures let a person review and override/reverse an individual decision.
    Non-compliant if documentation or code states that decisions take effect without human review or are final.
  search_terms: [override, review, reverse, appeal, manual review, human review, final, handover]
```

## Policies

[`policies/`](policies) contains one example per input type: EU AI Act articles 4, 5, 9–15, 19 and 50
([`eu_ai_act_core.md`](policies/eu_ai_act_core.md)), GDPR articles 5, 13, 22, 25, 30, 32, 35
([`gdpr_core.md`](policies/gdpr_core.md)), an internal responsible-AI policy with requirement ids
([`internal_responsible_ai.md`](policies/internal_responsible_ai.md)), a checklist with explicit rule links
([`security_baseline_checklist.yaml`](policies/security_baseline_checklist.yaml)) and a held-out bank standard
([`northwind_model_risk_standard.md`](policies/northwind_model_risk_standard.md)). Any Markdown/text policy with
articles, numbered paragraphs, points or `**ID**` items, and any YAML/JSON list of controls can be audited.

## Quickstart

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"     # Linux/macOS: .venv/bin/python
.\.venv\Scripts\compliance-auditor setup-opa           # downloads the OPA binary into tools/
ollama pull qwen3:4b-instruct                          # optional: the LLM agents (any Ollama model works)

# deterministic baseline (no LLM, ~1 s)
.\.venv\Scripts\compliance-auditor audit --policy policies\eu_ai_act_core.md --app demo_apps\hr_screening
# agentic audit with a local model, keeping every prompt and reply as an audit trail
.\.venv\Scripts\compliance-auditor audit --policy policies\gdpr_core.md --app demo_apps\hr_screening `
    --llm ollama:qwen3:4b-instruct --transcript reports\transcript.jsonl
```

Other backends: `--llm openai:<model>` (any OpenAI-compatible endpoint: `OPENAI_BASE_URL`, `OPENAI_API_KEY`),
`--llm azure:<deployment>` (Azure OpenAI / Microsoft Foundry: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`) and
`--llm hf:<model id>` (transformers on a local GPU, `pip install -e ".[hf]"`). Credentials can be put in a
git-ignored `.env` file. `OLLAMA_HOST` selects the Ollama server and `OLLAMA_NUM_CTX` its context size (default
6144). Other commands: `compliance-auditor rules` (catalog), `inspect-policy --policy P` (requirements extracted
from a policy), `evaluate`, `compare`.

### As a CI gate

`--fail-on` turns the audit into a gate: the command exits with code 2 if a requirement has one of the given
statuses. [`.github/workflows/compliance-auditor.yml`](../.github/workflows/compliance-auditor.yml) runs the tests, an
evaluation regression gate, audits of the demo applications and an example gate, and publishes the reports.

```yaml
- run: compliance-auditor audit --policy policies/internal_responsible_ai.md --app . --fail-on non_compliant,gap
```

## Evaluation (Experiment 3)

Four demo applications with planted, documented compliance properties and ground truth kept outside the
applications ([`evaluation/ground_truth/`](evaluation/ground_truth)):

| Application | Risk tier | Planted properties (examples) |
| --- | --- | --- |
| `hr_screening` (TalentRank) | high (Annex III 4) | 30-day log retention, automatic rejection without human review, no kill switch, outdated model card, public unencrypted DB, hard-coded key, e-mails in logs |
| `support_chatbot` (HelpBot) | limited (Art. 50) | AI disclosure and `ai_generated` marker present, PII redaction, lifecycle rules; container runs as root |
| `citizen_score` (CivicTrust) | prohibited (Art. 5(1)(c)) | social scoring for social housing → audit halted |
| `credit_scoring` (CreditPilot), **held out** | high (Annex III 5(b)) | different vocabulary (journal, maintenance mode, overturn, SYSTEM_CARD.md), Azure; public PostgreSQL, 90-day retention, hard-coded token |

The development suite ([`evaluation/suite.yaml`](evaluation/suite.yaml), 9 audits, 118 clauses) was used while
writing the rules. The held-out suite ([`evaluation/suite_heldout.yaml`](evaluation/suite_heldout.yaml), 3 audits,
39 clauses, including an unseen policy) was written after the rule catalog was frozen and measures generalisation.
Metrics: verdict accuracy and macro-F1 (alternative defensible verdicts listed in the ground truth count as correct),
finding precision/recall/F1, applicability, evidence recall at file and line level, citation precision and
hallucination rate, risk-tier accuracy, LLM calls and time. Reproduce with
[`evaluation/run_experiments.ps1`](evaluation/run_experiments.ps1) or, on a Kaggle GPU, with
[`notebooks/Experiment3_AgenticOrchestration_Kaggle.ipynb`](notebooks/Experiment3_AgenticOrchestration_Kaggle.ipynb).
The notebook is short (19 cells) and self-contained: one cell carries the package, rules, policies, demo applications
and ground truth as a compressed bundle with a SHA-256 checksum and unpacks them; the notebook then installs Open Policy
Agent and Ollama and runs the experiment (upload it to Kaggle, choose a GPU, turn Internet on, *Run All*). It also runs
locally with Ollama (default model `qwen3:4b-instruct`) in VS Code or Jupyter, writing everything to `notebooks/exp3/`.
It is generated from the repository; after changing any of those files, regenerate it with
`python notebooks/build_experiment3_notebook.py` (it checks that the bundle reproduces the files exactly).
Results: [`evaluation/results/`](evaluation/results) and [`documentation/Assignment 3.md`](../documentation/Assignment%203.md).

## Repository layout

```text
src/compliance_auditor/   the package: orchestrator.py (LangGraph), agents/ (6 agents), evidence/ (workspace, BM25,
                          IaC parsing, tools), rules/ (catalog, OPA, YAML engine), verifier.py, report/, eval/, llm/
rules/                    rule catalog: rego/, yaml/, nl/
policies/                 example input policies
demo_apps/                applications to audit (no ground truth inside)
evaluation/               suites, ground truth, run_experiments.ps1, results/
tests/                    pytest suite (scripted-LLM tests of every orchestration loop)
notebooks/                Experiments 1-3 (Kaggle); build_experiment3_notebook.py generates the Experiment 3 notebook
documentation/            assignments
```

## Earlier experiments

- [Experiment 1](notebooks/Experiment1_Qwen3-4B_KICS_RealKaggleRun.ipynb): Qwen3-4B fine-tuned with LoRA on KICS
  infrastructure-as-code rules (macro-F1 0.80 in-domain, 0.82 on the GCP out-of-distribution split).
- [Experiment 2](notebooks/Experiment2_AgenticPipeline_RealKaggleRun.ipynb): a fixed four-stage RAG pipeline over EU
  AI Act / GDPR obligations and a corpus of unrelated repositories (275 of 300 requirements ended as
  insufficient evidence). Experiment 3 replaces the fixed pipeline with agentic orchestration over one concrete
  application, deterministic rules and verified citations.

This is a research prototype, not legal advice: borderline verdicts and the human review queue need a qualified reviewer.
