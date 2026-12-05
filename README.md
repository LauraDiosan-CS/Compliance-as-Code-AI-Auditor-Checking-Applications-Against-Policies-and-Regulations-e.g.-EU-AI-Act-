# Compliance-as-Code-AI-Auditor-Checking-Applications-Against-Policies-and-Regulations

#### Key Dataset Characteristics & Split Strategy:

| Split | Compliant | Non-Compliant | Insufficient Evidence | Total Samples | Unique Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Train** | 1,030 | 1,227 | 473 | **2,730** | 641 |
| **Validation** | 153 | 159 | 61 | **373** | 80 |
| **Test (In-Domain)** | 141 | 175 | 57 | **373** | 81 |
| **Test OOD (GCP Holdout)** | 131 | 144 | 81 | **356** | 81 |
| **Total** | **1,455** | **1,705** | **672** | **3,832** | **883** |

#### Key Observations during Data Engineering:
- **Preventing Shortcut Learning (Leak Sanitization)**:
  - *Problem*: In raw benchmark datasets, roughly **46% of test files** contained explicit indicator tokens in their filenames or comments (e.g., `positive_test.tf`, `# insecure configuration`).
  - *Remediation*: We implemented an automated regex sanitizer to strip all comments and rename identifiers to neutral tokens (`res1`, `obj1`). Label leakage dropped from 46% to **0.0%**, ensuring the model evaluates actual semantic properties rather than superficial cues.
- **Synthesizing Negative Controls (`insufficient_evidence`)**:
  - In real-world audits, the auditor frequently inspects files completely unrelated to a specific rule. We generated **672 negative-control examples** by pairing rules with mismatched resource blocks, teaching the model to state *"insufficient evidence"* rather than guessing.
- **Strict Rule Splitting & Out-of-Distribution (OOD) Holdout**:
  - To ensure the model does not memorize rules, splits were performed strictly by `query_id` (zero rule overlap between train and test).
  - Furthermore, all Google Cloud Platform (`GCP`) rules were held out entirely as an out-of-distribution benchmark (`test_ood`), testing how well knowledge learned on AWS/Azure/Kubernetes generalizes to a new provider.

### Legal Frameworks & Codebase Evidence

To evaluate unstructured, high-level regulations, we integrated two statutory datasets with a multi-language codebase corpus:

- **EU AI Act (`safelegalaidata/eu-ai-act-structured`)**:
  - 677 atomic obligations across 118 articles, each quoting the exact statutory paragraph (e.g., Article 13 transparency, Article 15 cybersecurity).
- **GDPR (`AYI-NEDJIMI/gdpr-en`)**:
  - 152 atomic obligations across 57 articles covering data minimization, encryption, and subject rights.
- **Codebase Evidence Corpus (`aioutfitters/llm-sast-v1`)**:
  - A diverse pool of **19,024 source files** from **3,055 public repositories** across 18 languages and configurations (Terraform, Dockerfile, Helm, Kubernetes, Python, Go, etc.). We sampled 500 diverse files across 292 repositories for live retrieval.

## Auditing Pipeline Architecture

We designed a dual-track architecture: a **Fine-Tuned Small Language Model (SLM)** for fast, deterministic code audits, and a **4-Stage Agentic RAG Pipeline** for complex regulatory oversight.

```mermaid
graph TD
    A[Legal & Policy Mandates<br/>EU AI Act / GDPR] --> B[Stage 1: Requirement Classifier]
    
    B -->|Deterministic Rule| C1[Direct Pattern Check<br/>Regex / Static Assertions]
    B -->|Subjective / Contextual| C2[Stage 2: Evidence Retrieval<br/>TF-IDF RAG over Codebase]
    
    C2 --> D[Stage 3: LLM Judgment<br/>DeepSeek-R1-8B]
    D --> E{Anti-Hallucination<br/>Citation Verifier}
    
    E -->|Valid Citation in Context| F[Verified Verdict]
    E -->|Ungrounded / Missing Line| G[Fallback: insufficient_evidence]
    
    C1 --> H[Stage 4: Unified Audit Report<br/>Status, Citations, Rationale]
    F --> H
    G --> H
```

---

### Step-by-Step Pipeline Flow

1. **Stage 1 — Requirement Classification**:
   - Regulatory clauses are parsed in batches.
   - The engine separates deterministic checks (e.g., encryption ciphers, default open ports) from contextual requirements needing human-like reasoning (e.g., risk management, human oversight).
2. **Stage 2 — Context-Aware Evidence Retrieval (RAG)**:
   - For subjective requirements, a TF-IDF vector search indexes the codebase corpus and retrieves the top-3 most relevant configuration files or source snippets.
3. **Stage 3 — Verdict with Anti-Hallucination Guardrail**:
   - The LLM receives the requirement and **only its own retrieved snippet**.
   - **Guardrail Mechanism**: The engine extracts the citations (line numbers and exact code) returned by the model and cross-references them against the actual retrieved file. If a citation references a phantom line, the verdict is automatically downgraded to `insufficient_evidence`.
4. **Stage 4 — Audit Report Generation**:
   - Outputs a structured compliance summary containing:
     - **Status**: `compliant`, `non_compliant`, or `insufficient_evidence`
     - **Citations**: File, line number, and offending code snippet
     - **Rationale**: Auditor reasoning linking the code line to the legal article

### Evaluation Highlights: In-Domain vs. Out-of-Distribution (OOD)

| Metric Area | In-Domain Test (`test`) | OOD Holdout (`test_ood` - GCP) | Key Takeaway |
| :--- | :--- | :--- | :--- |
| **Overall Accuracy** | **77.2%** | **79.8%** | High baseline compliance detection across all splits |
| **Macro F1 Score** | **0.8018** | **0.8168** | Stable performance without provider overfitting |
| **Violation Recall** | **80.6%** | **87.5%** | Catches the vast majority of real non-compliant lines |
| **Negative Control F1** | **0.9189** | **0.9620** | Effectively ignores irrelevant configuration files |
| **Citation Line F1** | **75.7%** | **48.1%** | Strong line precision in-domain; syntax gap in OOD |
| **Hallucinated Citations** | **1.4%** | **4.9%** | Very few ungrounded line citations |

---

###  What the Results Mean (Key Observations for Discussion)

1. **Zero-Leakage Generalization**:
   - The model achieved an **0.8168 Macro F1** on the unseen GCP holdout split. This confirms that the model is learning general infrastructure security semantics (e.g., open CIDR ranges, missing encryption keys) rather than memorizing AWS/Azure-specific syntax.
2. **High Robustness Against False Alarms**:
   - With an F1 score above **91% on `insufficient_evidence`**, the model avoids hallucinating compliance violations when presented with unrelated infrastructure templates.
3. **The "Citation Precision" Gap on OOD Data**:
   - While the model correctly identified non-compliant GCP resources (87.5% recall), the exact line-level citation accuracy dropped from **75.7%** (in-domain) to **48.1%** (OOD). This shows that while high-level policy violation detection transfers well across cloud providers, exact line localization is sensitive to provider-specific syntax.
4. **Performance by Compliance Category**:
   - Categories with direct attribute definitions (**Best Practices: 92.6%**, **Insecure Configurations: 86.7%**, **Observability & Logging: 81.2%**, **Access Control: 81.1%**) performed exceptionally well.
   - Categories involving multi-block network topologies (**Networking & Security Groups: 53.8%**) proved more challenging, highlighting the need for multi-file graph context.
5. **Agentic Guardrail Effectiveness**:
   - In the natural-language regulatory pipeline, whenever DeepSeek-R1 encountered ambiguous context or produced ungrounded line references, the verification guardrail intercepted the output and marked it as `insufficient_evidence`, preventing false approvals.
  
## Agentic experiment
The system combines:

- Six LLM agents for extraction, classification, routing, investigation, judging and review.
- Deterministic Rego, YAML and risk-scope checks.
- A LangGraph orchestrator.
- Citation verification and a critic.
that takes a policy and an application repository and produces an auditable report. Each verdict must link to repository evidence (`file:line`) or to a documented search gap.

### Architecture

```mermaid
flowchart LR
    IN([Policy + application]) --> PA[Policy Analyst]
    PA --> RC[Risk Classifier]
    RC --> RM[Rule Mapper]
    RM -->|deterministic rule| RE[Rule Engine<br/>OPA/Rego + YAML]
    RM -->|needs interpretation| INV[Evidence Investigator<br/>ReAct]
    RE -->|inconclusive| INV
    INV --> J[Compliance Judge]
    RE --> J
    J --> CV{Citation Verifier}
    CV -->|rejected| INV
    CV -->|accepted| CR{Critic}
    CR -->|unsupported| INV
    CR -->|supported| OUT
    CV --> OUT
    OUT[Report: JSON / MD / HTML]
```

### Agent roles

| Component | Responsibility |
| --- | --- |
| Policy Analyst | Converts policy clauses into atomic, checkable requirements. |
| Risk Classifier | Determines risk tier and application profile, with grounded citations. |
| Rule Mapper | Routes requirements to rules or natural-language interpretation. |
| Rule Engine | Runs 41 deterministic Rego/YAML/natural-language checks. |
| Evidence Investigator | Searches and reads evidence using a ReAct loop and ledger. |
| Compliance Judge | Assigns `compliant`, `non_compliant`, `gap`, or `insufficient_evidence`. |
| Citation Verifier | Checks that every quote exists in the cited file and line span. |
| Critic | Reviews compliant verdicts and sends unsupported decisions back for re-investigation. |
| Report Writer | Produces traceability, findings, review queue and audit trail. |

The system has deterministic fallbacks for every LLM step, so an audit can still run as a keyword/rule baseline.

### Key improvements over previous experiment

| Previous experiment weakness | Agentic experiment response |
| --- | --- |
| Requirements could be routed to missing deterministic rules | Rule Mapper searches a 41-rule catalog and routes explicitly |
| Unparseable LLM batches without retry | Structured JSON, schema validation, retry, and deterministic fallback |
| One weak retrieval pass | ReAct investigation with at most three tool calls per round |
| Evidence spread across unrelated repositories | Every audit uses one concrete application repository |
| Citation checks did not verify exact lines | Line-level quote verification and Critic review |
| Reliability depended entirely on the model | Deterministic rule engine and fallbacks preserve audit completion |

Advanced switches include Hybrid RAG, a knowledge graph and DSPy-optimized judge instructions. These techniques were useful in isolated cases but did not consistently improve end-to-end accuracy.

### Main results
The held-out application is `credit_scoring`: 39 clauses across EU AI Act, GDPR and an internal Northwind standard.

| Configuration | Accuracy | Macro-F1 | Finding F1 | Evidence recall | Citation precision |
| --- | --- | --- | --- | --- | --- |
| Deterministic baseline | 0.359 | 0.307 | 0.353 | 0.875 | - |
| **Full agentic** | **0.821** | **0.748** | 0.588 | 0.885 | **1.000** |
| Pipeline without investigator | 0.897 | 0.650 | 0.714 | 0.933 | 0.978 |
| Without Critic | 0.872 | 0.789 | 0.706 | 0.929 | 0.978 |
| + Knowledge graph | 0.846 | 0.629 | **0.737** | 0.889 | 0.979 |
| + Hybrid RAG | 0.769 | 0.592 | 0.632 | 0.917 | 1.000 |
| + DSPy judge | 0.795 | 0.517 | 0.588 | 0.846 | 1.000 |

### Main conclusions:

- **Generalization is the main gain:** the deterministic baseline falls from 0.966 on development data to 0.359 held-out, while the agentic system reaches 0.821.
- **The investigator loop is not always beneficial:** the pipeline without it has higher accuracy and finding F1 in some runs, although lower macro-F1.
- **Citation hallucination was avoided:** the full agentic result has citation precision of 1.000.
- **The Critic can reduce accuracy:** it changed correct verdicts into incorrect ones on held-out examples.

## More informations
More informations regarding this project can be found at [Assignment 1](documentation/Assignment%201.md), [Assignment 2](documentation/Assignment%202.md) and [Assignment 3](documentation/Assignment%203.md) (code and usage: [Assignment 3/README.md](Assignment%203/README.md)).
