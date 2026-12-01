"""Build notebooks/Experiment3_AgenticOrchestration_Kaggle.ipynb, a short, self-contained Kaggle notebook.

The notebook carries the whole auditor (package code, rule catalog, policies, demo applications and ground truth) as
one compressed bundle that it unpacks to disk, installs the dependencies, Open Policy Agent and an Ollama model, and
runs Experiment 3. Nothing has to be cloned or uploaded. Run this script again after changing any of those files:

    python notebooks/build_experiment3_notebook.py
"""

from __future__ import annotations

import base64
import hashlib
import json
import lzma
import os
import tempfile
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "Experiment3_AgenticOrchestration_Kaggle.ipynb"
EMBEDDED_DIRS = ["src/compliance_auditor", "rules", "policies", "demo_apps", "evaluation/ground_truth"]
SKIPPED_PARTS = {"__pycache__", ".pytest_cache"}
BUNDLE_LINE = 8000  # characters of the base64 bundle per source line

INTRO = r"""# 04 — Experiment 3: agentic orchestration for compliance auditing

**Policy in, auditable compliance report out.** This notebook is self-contained: it carries the whole system in one
compressed cell, unpacks it and runs it, on a Kaggle GPU or on a local machine with Ollama. Nothing has to be cloned or
uploaded.

The auditor takes a policy (EU AI Act, GDPR, an internal policy or a checklist) and the repository of an application,
and produces a report in which every requirement is linked to the evidence that decides it (`file:line`) or to a
documented gap. Six LLM agents are coordinated by a **LangGraph** state graph, next to deterministic components:

| Agent / component | Role |
| --- | --- |
| Policy Analyst (LLM) | policy clauses → atomic, verifiable requirements |
| Risk Classifier (LLM) | EU AI Act risk tier and system profile, with verified citations |
| Rule Mapper (LLM) | chooses Rego / YAML / natural-language rules from the catalog, plans the search |
| Evidence Investigator (LLM, ReAct) | searches the repository with tools (grep, read_file, search_docs, list_files, parse_iac) |
| Compliance Judge (LLM) | verdict with line-level citations |
| Critic (LLM) | checks that the cited lines support a "compliant" verdict |
| Orchestrator, Rule Engine (OPA + YAML), Citation Verifier, Report Writer | deterministic |

**Contents:** 0. settings · 1. the system and its inputs (code, rules, policies, demo applications, ground truth) ·
2. setup (dependencies, Open Policy Agent, model) · 3. one audit, step by step · 4. Experiment 3 runs · 5. results.

**On Kaggle:** Accelerator = GPU T4 x2 (or P100), Internet = On. With the default model there (`qwen3:8b` in Ollama),
*Run All* takes roughly 2–3 hours; use *Save Version → Save & Run All (Commit)* to keep the outputs.

**Locally:** start Ollama and pull the local default model (`ollama pull qwen3:4b-instruct`, 2.5 GB), open the notebook
in VS Code or Jupyter with a Python ≥ 3.10 kernel and *Run All*. Everything is written to `exp3/` next to the notebook.
The local defaults (first code cell) replace the full development suite by its 4-audit subset; on a 4 GB GPU the
evaluation runs still take a few hours.

Sections 0–3 take a few minutes, so the notebook can also be explored interactively."""

SETTINGS = r"""import os
import sys
import time
from pathlib import Path

ON_KAGGLE = sys.platform == "linux" and Path("/kaggle/working").is_dir()  # on Windows, "/kaggle" would mean C:\kaggle

# Model used by all six agents, as "backend:model":
#   "ollama:qwen3:8b"            default on Kaggle (T4 / P100; thinking disabled)
#   "ollama:qwen3:4b-instruct"   default on a local machine (fits a 4 GB GPU); "ollama:qwen3:14b" larger
#   "azure:<deployment>", "openai:<model>"   cloud models, credentials from Kaggle Secrets or environment variables
#   "none"                       no model: deterministic baseline only
LLM = "ollama:qwen3:8b" if ON_KAGGLE else "ollama:qwen3:4b-instruct"

# Evaluation runs of section 4 (see the table there). The full development suite takes many hours on a small GPU, so a
# local run audits its 4-audit subset instead.
RUNS = ["dev_offline", "heldout_offline", "heldout_agentic", "heldout_pipeline", "heldout_no_critic"] + (
    ["dev_agentic"] if ON_KAGGLE else ["devsubset_offline", "devsubset_agentic"])

# Requirements of the internal policy audited step by step in section 3.
DEMO_REQUIREMENTS = ["RAI-01", "RAI-02", "RAI-03", "RAI-04"]

VERBOSE = False  # True: print every agent step during the evaluation runs, not only one line per audit

if "WORKDIR" not in globals():  # running this cell again must not nest exp3/exp3
    WORKDIR = Path("/kaggle/working/exp3") if ON_KAGGLE else Path.cwd() / "exp3"
RESULTS = WORKDIR / "results"
RESULTS.mkdir(parents=True, exist_ok=True)
os.chdir(WORKDIR)
print(f"working directory {WORKDIR} (Kaggle: {ON_KAGGLE}), model {LLM}")"""

SYSTEM = r"""## 1. The system and its inputs

The next cell unpacks the auditor and everything it audits: the package `src/compliance_auditor/`, the rule catalog
`rules/`, the five policies, the four demo applications and the ground truth. These __FILES__ files are the files of the
repository (where the code is covered by unit tests), compressed into one cell and checked with a SHA-256 checksum. Any
of them can be read after unpacking, e.g. `print(Path("src/compliance_auditor/orchestrator.py").read_text())`.

```text
policy + application
 → Policy Analyst → Risk Classifier → scope (applicable? prohibited practice → audit halted)
 → for each requirement:
     Rule Mapper → Rule Engine (Rego / YAML) ──────── violation found ──────→ Citation Verifier
                 ↘ Evidence Investigator (ReAct) → Compliance Judge → Citation Verifier → Critic (on "compliant")
                   ↖───────── rejected citation or Critic objection (at most 2 rounds) ─────────┘
 → Report Writer (JSON, Markdown, HTML)
```

- **Orchestrator** (`orchestrator.py`): a LangGraph state graph with ten nodes and conditional edges. The phases are
  fixed, which keeps audits reproducible and explainable; inside them the agents choose their actions. A rejected
  citation or a Critic objection sends the requirement back to the investigator with feedback (an evaluator–optimizer
  loop) until `max_attempts` is reached; a violation found by a deterministic rule is conclusive on its own.
- **Agents** (`agents/`): every agent has a prompt, a strict JSON reply schema and a deterministic fallback, used when no
  model is configured or a reply stays invalid. Whether a requirement applies (e.g. only to high-risk systems) is taken
  from explicit phrases of the clause, never from a model's guess. The Evidence Investigator works on a read-only view
  of the application (`evidence/`: BM25 over documentation chunks and code windows, Terraform / Kubernetes / Dockerfile
  parsing with line numbers) and registers every tool result in an evidence ledger; the Judge can only cite its items.
- **Rule catalog** (`rules/`, 41 rules): 9 Rego policies evaluated by Open Policy Agent on Terraform, Kubernetes and
  Dockerfiles (log retention, encryption at rest, public storage and databases, open ingress, TLS, non-root containers,
  expiry of personal data); 12 YAML structural checks (files, sections, patterns, values that must agree across files);
  20 natural-language criteria judged by the Compliance Judge, whose `offline` patterns serve only the deterministic
  baseline.
- **Citation Verifier** (`verifier.py`): accepts a citation only if its quote is in the cited file and inside the lines
  shown to the judge; wrong line numbers are relocated, invented quotes are rejected.
- **LLM layer** (`llm/`): every call returns one JSON object validated against a pydantic schema (retried once at
  temperature 0.4), with usage statistics and an optional transcript of every prompt and reply; backends: Ollama,
  OpenAI-compatible / Azure OpenAI, Hugging Face transformers.

**Inputs.** Five policies, one per input type: EU AI Act articles 4, 5, 9–15, 19 and 50; GDPR articles 5, 13, 22, 25,
30, 32 and 35; an internal responsible-AI policy with requirement ids; a security checklist that names its rules; and
the held-out Northwind bank standard, phrased without the vocabulary of the rules. Four small applications, written as
audit targets with planted and documented compliance properties:

| Application | Risk tier | Planted properties (examples) |
| --- | --- | --- |
| `hr_screening` (TalentRank) | high (Annex III 4) | 30-day log retention, automatic rejection without human review, no kill switch, outdated model card, public unencrypted database, hard-coded key, e-mails in logs |
| `support_chatbot` (HelpBot) | limited (Art. 50) | AI disclosure and `ai_generated` marker present, PII redaction, lifecycle rules; the container runs as root |
| `citizen_score` (CivicTrust) | prohibited (Art. 5(1)(c)) | social scoring for social housing → audit halted |
| `credit_scoring` (CreditPilot), **held out** | high (Annex III 5(b)) | different vocabulary (event journal, maintenance mode, overturn, SYSTEM_CARD.md), Azure; public PostgreSQL, 90-day retention, hard-coded token |

The rules were written while looking at the first three applications (development suite: 9 audits, 118 clauses).
CreditPilot and the Northwind standard were written after the rule catalog was frozen (held-out suite: 3 audits,
39 clauses): they measure generalisation, like the GCP out-of-distribution split of Experiment 1. The ground truth
(`evaluation/ground_truth/`) is kept outside the applications, so the auditor cannot read it: every clause has an
expected status, optional `accept` alternatives that are also defensible, and the gold evidence lines."""

# The unpack cell; the builder fills in the bundle (the repository files as UTF-8 JSON, xz-compressed, base64-encoded).
UNPACK = r'''import base64
import hashlib
import json
import lzma
from collections import Counter
from pathlib import Path


def unpack(bundle: str, sha256: str) -> None:
    data = lzma.decompress(base64.b64decode(bundle))
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError("the bundle is damaged: regenerate the notebook with notebooks/build_experiment3_notebook.py")
    files, count, lines = json.loads(data), Counter(), Counter()
    for rel, text in files.items():
        path = Path(rel)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"unexpected path in the bundle: {rel}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        group = "/".join(path.parts[:2]) if path.parts[0] in ("src", "demo_apps") else path.parts[0]
        count[group] += 1
        lines[group] += len(text.splitlines())
    print(f"{len(files)} files unpacked into {Path.cwd()} (sha256 {sha256[:12]}):")
    for group in count:
        print(f"  {group:28s} {count[group]:3d} files {lines[group]:6d} lines")


# The repository files of the experiment, generated by notebooks/build_experiment3_notebook.py.
unpack(sha256="__SHA256__", bundle=(
__CHUNKS__
))'''

SETUP = r"""## 2. Setup: dependencies, Open Policy Agent and the model

On Kaggle, `pip` may print dependency conflicts with unrelated preinstalled packages; they can be ignored. For a cloud
model (`azure:` / `openai:`), add the credentials under *Add-ons → Secrets* with the names `AZURE_OPENAI_ENDPOINT` and
`AZURE_OPENAI_API_KEY` (or `OPENAI_API_KEY` and `OPENAI_BASE_URL`) and attach them to the notebook; locally, set them as
environment variables before starting Jupyter / VS Code. A local Ollama server on another address is chosen the same
way, with `OLLAMA_HOST`."""

INSTALL = r"""import importlib
import importlib.metadata
import subprocess

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "langgraph>=1.0", "pydantic>=2.7", "pyyaml>=6.0",
                "python-hcl2>=8.0,<9", "requests>=2.31"], check=True)
sys.path.insert(0, str(WORKDIR / "src"))
importlib.invalidate_caches()

import compliance_auditor
from compliance_auditor.cli import main as compliance_auditor_cli
from compliance_auditor.rules import find_opa

print(f"compliance_auditor {compliance_auditor.__version__} from {Path(compliance_auditor.__file__).parent} | Python "
      f"{sys.version.split()[0]} | langgraph {importlib.metadata.version('langgraph')} | python-hcl2 "
      f"{importlib.metadata.version('python-hcl2')}")

# Open Policy Agent evaluates the Rego rules.
if find_opa() is None:
    opa_dir = Path("/tmp/opa") if ON_KAGGLE else WORKDIR / "tools"
    compliance_auditor_cli(["setup-opa", "--dest", str(opa_dir)])
    os.environ["OPA_PATH"] = str(opa_dir / ("opa.exe" if os.name == "nt" else "opa"))
OPA_BIN = find_opa()
print(subprocess.run([OPA_BIN, "version"], capture_output=True, text=True).stdout.splitlines()[0])
check = subprocess.run([OPA_BIN, "check", "--strict", "rules/rego"], capture_output=True, text=True)
print("Rego rules:", "OK (opa check --strict)" if check.returncode == 0 else check.stdout + check.stderr)"""

MODEL = r"""import shutil

import requests

BACKEND = LLM.split(":", 1)[0]
if BACKEND == "ollama":
    MODEL = LLM.split(":", 1)[1]
    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434").split("://")[-1].rstrip("/").replace("0.0.0.0", "127.0.0.1")
    os.environ["OLLAMA_HOST"] = host if ":" in host else host + ":11434"
    OLLAMA = "http://" + os.environ["OLLAMA_HOST"]
    # Fixed for the whole run: changing the context size between calls would make Ollama reload the model.
    os.environ["OLLAMA_NUM_CTX"] = "8192" if ON_KAGGLE else "6144"

    def ollama_up() -> bool:
        try:
            return requests.get(f"{OLLAMA}/api/version", timeout=3).ok
        except requests.RequestException:
            return False

    if not ollama_up() and ON_KAGGLE:
        installed_ok = shutil.which("ollama") is not None
        if not installed_ok:
            print("installing Ollama ...")
            subprocess.run("apt-get -qq update > /dev/null && apt-get -qq install -y zstd pciutils > /dev/null", shell=True)
            install = subprocess.run("curl -fsSL https://ollama.com/install.sh | sh > /tmp/ollama_install.log 2>&1", shell=True)
            installed_ok = install.returncode == 0
            if not installed_ok:
                print(Path("/tmp/ollama_install.log").read_text()[-2000:])
        if installed_ok:
            # Flash attention and an 8-bit KV cache leave more GPU memory for the model.
            server_env = dict(os.environ, OLLAMA_FLASH_ATTENTION="1", OLLAMA_KV_CACHE_TYPE="q8_0")
            ollama_server = subprocess.Popen(["ollama", "serve"], env=server_env, stdout=open("/tmp/ollama.log", "w"),
                                             stderr=subprocess.STDOUT)
            for _ in range(60):
                if ollama_up():
                    break
                time.sleep(1)
    if ollama_up():
        installed = {m["name"] for m in requests.get(f"{OLLAMA}/api/tags", timeout=10).json().get("models", [])}
        if MODEL not in installed:
            started = time.time()
            print(f"pulling {MODEL} ...")
            requests.post(f"{OLLAMA}/api/pull", json={"model": MODEL, "stream": False}, timeout=7200).raise_for_status()
            print(f"pulled in {time.time() - started:.0f}s")
        print(f"Ollama {requests.get(f'{OLLAMA}/api/version', timeout=3).json()['version']}, model {MODEL}")
    else:
        print(f"No Ollama server at {OLLAMA}{'' if ON_KAGGLE else ' (start Ollama or set OLLAMA_HOST)'}: the LLM runs are "
              "skipped, only the deterministic baseline runs.")
        LLM = "none"
elif BACKEND in ("azure", "openai") and ON_KAGGLE:
    from kaggle_secrets import UserSecretsClient

    secrets = UserSecretsClient()
    for name in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_API_VERSION", "OPENAI_API_KEY",
                 "OPENAI_BASE_URL"):
        try:
            os.environ[name] = secrets.get_secret(name)
        except Exception:
            pass

if ON_KAGGLE:
    print(subprocess.run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv"],
                         capture_output=True, text=True).stdout)
print("LLM for the agents:", LLM)"""

DEMO_INTRO = r"""## 3. One audit, step by step

First the orchestration graph as LangGraph compiles it (the image is rendered by the mermaid.ink web service). Then an
audit of TalentRank, the high-risk recruitment application, against four requirements of the internal policy: record
keeping (RAI-01, RAI-02) and human oversight (RAI-03, RAI-04). The log shows the agents at work; then a table shows, per
requirement, which agents ran and what they decided, followed by the report itself."""

GRAPH = r"""from IPython.display import Image, Markdown, display

from compliance_auditor.agents import AgentContext
from compliance_auditor.evidence.iac import parse_iac
from compliance_auditor.evidence.search import ChunkIndex
from compliance_auditor.evidence.workspace import Workspace
from compliance_auditor.orchestrator import build_graph
from compliance_auditor.policy import load_policy
from compliance_auditor.rules import RuleCatalog, RuleEngine

ws = Workspace("demo_apps/hr_screening")
iac = parse_iac(ws)
catalog = RuleCatalog.load()
context = AgentContext(ws=ws, index=ChunkIndex(ws), iac=iac, catalog=catalog, rules=RuleEngine(catalog, ws, iac))
graph = build_graph(context, load_policy("policies/internal_responsible_ai.md"), []).get_graph()
try:
    display(Image(graph.draw_mermaid_png()))
except Exception as exc:
    print(f"(image not available: {exc})")
    print(graph.draw_mermaid())"""

DEMO = r"""from compliance_auditor.llm import create_llm
from compliance_auditor.orchestrator import Auditor
from compliance_auditor.report import to_markdown, write_reports

source = Path("policies/internal_responsible_ai.md").read_text(encoding="utf-8").splitlines()
excerpt = [line for line in source if any(line.startswith(f"- **{rid}**") for rid in DEMO_REQUIREMENTS)]
Path("policies/demo_excerpt.md").write_text("# Acme Corp — Responsible AI policy (excerpt)\n\n" + "\n".join(excerpt) + "\n",
                                            encoding="utf-8")

demo_llm = create_llm(LLM, transcript=str(RESULTS / "demo.transcript.jsonl"))
demo = Auditor("policies/demo_excerpt.md", "demo_apps/hr_screening", llm=demo_llm, log=print).run()
write_reports(demo, RESULTS / "demo")
print("\nsummary:", {k: v for k, v in demo.summary.items() if v})
print(f"LLM calls by agent: {demo.usage.calls_by_agent}; {demo.usage.seconds:.0f}s of model time; audit {demo.seconds:.0f}s")"""

TRACE = r"""def cell(text) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


rows = ["| Requirement | Verdict | Agent steps |", "| --- | --- | --- |"]
for r in demo.results:
    steps = "<br>".join(f"**{t.step}**: {cell(t.detail)}" for t in r.trace) or cell(r.verdict.rationale)
    rows.append(f"| {r.requirement.id} | {r.verdict.status} ({r.verdict.method}) | {steps} |")
display(Markdown("\n".join(rows)))
display(Markdown(to_markdown(demo)))"""

RUNS_INTRO = r"""## 4. Experiment 3: evaluation runs

| Run | Suite | Configuration |
| --- | --- | --- |
| `dev_offline` | development: 9 audits, 118 clauses | deterministic baseline, no LLM |
| `heldout_offline` | held-out: 3 audits, 39 clauses | deterministic baseline, no LLM |
| `heldout_agentic` | held-out | full agentic system |
| `heldout_pipeline` | held-out | Experiment-2-style single pass: seed retrieval → judge, no tool loop, no retries, no critic |
| `heldout_no_critic` | held-out | agentic system without the Critic |
| `dev_agentic` | development | full agentic system (default on Kaggle) |
| `devsubset_offline` | development subset: 4 audits | deterministic baseline, no LLM (default locally) |
| `devsubset_agentic` | development subset | full agentic system (default locally, instead of `dev_agentic`) |

Every run writes `metrics.json`, `metrics.md` (with the list of errors), `rows.json` and the JSON / Markdown / HTML report
of every audit to `results/<run>/`; LLM runs also keep the transcript of every prompt and reply. A run that fails is
reported and the next one starts."""

RUN = r"""import traceback

from compliance_auditor.config import AuditSettings
from compliance_auditor.eval import run_suite

PLANS = {
    "dev_offline": ("evaluation/suite.yaml", False, AuditSettings()),
    "heldout_offline": ("evaluation/suite_heldout.yaml", False, AuditSettings()),
    "heldout_agentic": ("evaluation/suite_heldout.yaml", True, AuditSettings()),
    "heldout_pipeline": ("evaluation/suite_heldout.yaml", True, AuditSettings(max_steps=0, max_attempts=1, critic=False)),
    "heldout_no_critic": ("evaluation/suite_heldout.yaml", True, AuditSettings(critic=False)),
    "devsubset_offline": ("evaluation/suite_dev_llm.yaml", False, AuditSettings()),
    "devsubset_agentic": ("evaluation/suite_dev_llm.yaml", True, AuditSettings()),
    "dev_agentic": ("evaluation/suite.yaml", True, AuditSettings()),
}


def run_log(message: str) -> None:
    if VERBOSE or message.startswith(("===", "    accuracy")):
        print(message)


for name in RUNS:
    suite, uses_llm, settings = PLANS[name]
    if uses_llm and LLM == "none":
        print(f"##### {name}: skipped (no LLM)")
        continue
    print(f"##### {name} ({LLM if uses_llm else 'no LLM'}), started {time.strftime('%H:%M:%S')}")
    llm = create_llm(LLM, transcript=str(RESULTS / f"{name}.transcript.jsonl")) if uses_llm else None
    started = time.time()
    try:
        m = run_suite(suite, RESULTS / name, llm=llm, settings=settings, label=name, log=run_log)
        print(f"{name}: accuracy {m['accuracy']:.3f} | macro-F1 {m['macro_f1']:.3f} | findings F1 "
              f"{m['findings']['f1']:.3f} | {m['llm_calls']} LLM calls | {time.time() - started:.0f}s\n")
    except Exception:
        traceback.print_exc()"""

RESULTS_INTRO = r"""## 5. Results

The comparison of all completed runs, then the per-case results and the list of errors of every run, and one report of
the held-out application audited by the agentic system. Reading the metrics: verdict accuracy and macro-F1 count the
alternative verdicts listed in the ground truth as correct; finding detection is about `non_compliant` or `gap`;
evidence recall counts correct compliant / non-compliant verdicts whose verified citations hit a gold line (±3 lines);
citation precision is the share of LLM-proposed citations that the Citation Verifier accepted."""

COMPARE = r"""from compliance_auditor.eval import compare_markdown

completed = [str(RESULTS / name / "metrics.json") for name in RUNS if (RESULTS / name / "metrics.json").exists()]
if completed:
    table = compare_markdown(completed)
    (RESULTS / "comparison.md").write_text(table, encoding="utf-8")
    display(Markdown(table))
else:
    print("no completed run")"""

DETAILS = r"""for name in RUNS:
    path = RESULTS / name / "metrics.md"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        display(Markdown(f"### {name}\n\n" + text[text.index("## Per case"):].replace("## ", "#### ")))

for run in ("heldout_agentic", "heldout_offline"):
    report = RESULTS / run / "reports" / "credit_scoring__eu_ai_act_core.md"
    if report.exists():
        display(Markdown(f"*Report of the `{run}` run:*\n\n" + report.read_text(encoding="utf-8")))
        break"""

ARCHIVE = r"""import shutil

archive = shutil.make_archive(str(WORKDIR.parent / "experiment3_results"), "zip", RESULTS)
print(f"{archive} ({os.path.getsize(archive) / 2**20:.1f} MB)")"""

NOTES = r"""### Notes

- The applications and their ground truth were written by the authors; the deterministic baseline was tuned on the
  development suite, so `dev_offline` is optimistic. The held-out suite is the fair comparison between configurations.
- Every verdict in the reports can be checked by hand: the cited lines are quoted with their file and line, and a
  verdict whose citations cannot be verified is never reported as compliant or non-compliant.
- To try another model, change `LLM` in the first code cell (for example `ollama:qwen3:14b`) and run again; the runs
  record the model, so `compare_markdown` can put several models side by side.
- The notebook is generated from the repository by `notebooks/build_experiment3_notebook.py`, which also checks that the
  bundle of section 1 reproduces the repository files exactly."""


def read(rel: str) -> str:
    # Only the line endings change: the notebook writes LF, as a checkout on Linux would.
    return (ROOT / rel).read_text(encoding="utf-8").replace("\r\n", "\n")


def files_under(rel: str) -> list[str]:
    return sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / rel).rglob("*")
                  if p.is_file() and not SKIPPED_PARTS & set(p.parts) and p.suffix != ".pyc")


def embedded_files() -> dict[str, str]:
    rels = [rel for top in EMBEDDED_DIRS for rel in files_under(top)]
    rels += [f"evaluation/{p.name}" for p in sorted((ROOT / "evaluation").glob("suite*.yaml"))]
    return {rel: read(rel) for rel in sorted(rels)}


def unpack_cell(files: dict[str, str]):
    data = json.dumps(files, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    encoded = base64.b64encode(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)).decode("ascii")
    chunks = "\n".join(f'    "{encoded[i:i + BUNDLE_LINE]}"' for i in range(0, len(encoded), BUNDLE_LINE))
    return new_code_cell(UNPACK.replace("__SHA256__", hashlib.sha256(data).hexdigest()).replace("__CHUNKS__", chunks))


def build() -> tuple[list, dict[str, str], object]:
    files = embedded_files()
    unpack = unpack_cell(files)
    cells = [new_markdown_cell(INTRO), new_markdown_cell("## 0. Settings"), new_code_cell(SETTINGS),
             new_markdown_cell(SYSTEM.replace("__FILES__", str(len(files)))), unpack,
             new_markdown_cell(SETUP), new_code_cell(INSTALL), new_code_cell(MODEL),
             new_markdown_cell(DEMO_INTRO), new_code_cell(GRAPH), new_code_cell(DEMO), new_code_cell(TRACE),
             new_markdown_cell(RUNS_INTRO), new_code_cell(RUN), new_markdown_cell(RESULTS_INTRO),
             new_code_cell(COMPARE), new_code_cell(DETAILS), new_code_cell(ARCHIVE), new_markdown_cell(NOTES)]
    return cells, files, unpack


def check_unpack(cell, files: dict[str, str]) -> None:
    """Runs the unpack cell in an empty directory and compares what it writes with the repository files."""
    previous = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            exec(cell.source, {"__name__": "unpack_check"})
            written = {p.relative_to(tmp).as_posix(): p.read_bytes().decode("utf-8")
                       for p in Path(tmp).rglob("*") if p.is_file()}
        finally:
            os.chdir(previous)
    differing = sorted(set(written) ^ set(files) | {rel for rel in set(written) & set(files) if written[rel] != files[rel]})
    if differing:
        raise SystemExit(f"the unpack cell does not reproduce the repository files: {differing[:10]}")


def main() -> None:
    cells, files, unpack = build()
    check_unpack(unpack, files)
    notebook = new_notebook(cells=cells, metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    })
    nbformat.validate(notebook)
    nbformat.write(notebook, NOTEBOOK)
    print(f"{NOTEBOOK.relative_to(ROOT)}: {len(cells)} cells, {len(files)} embedded files, "
          f"{NOTEBOOK.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
