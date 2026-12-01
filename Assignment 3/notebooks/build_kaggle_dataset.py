"""Build the Kaggle dataset of Experiment 3: one zip with everything the notebook runs.

The zip holds the auditor package (src/compliance_auditor), the rule catalog with the Rego unit tests (rules/), the
policies, the demo applications and the evaluation suites with their ground truth, plus a manifest.json with the
SHA-256 of every file. The notebook copies these files into its working directory and refuses a dataset whose version
differs from its DATASET_VERSION, so the experiment always runs on the files it describes.

    python notebooks/build_kaggle_dataset.py

Then upload notebooks/kaggle_dataset/compliance-auditor-exp3.zip on Kaggle (Datasets -> New Dataset, or New Version),
attach it to the notebook (Add Input) and set DATASET_VERSION in section 1 of the notebook to the printed version.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "kaggle_dataset" / "compliance-auditor-exp3.zip"
DIRS = ["src/compliance_auditor", "rules", "policies", "demo_apps", "evaluation/ground_truth"]
SKIPPED_PARTS = {"__pycache__", ".pytest_cache"}
README = """# Compliance auditor: Experiment 3

Input of the notebook `Experiment3_AgenticOrchestration_Kaggle.ipynb`, built from the repository by
`notebooks/build_kaggle_dataset.py`.

- `src/compliance_auditor/`: the auditor (LangGraph orchestration, six agents, evidence tools, rule engines, report)
- `rules/`: Rego policies with their unit tests (`*_test.rego`), YAML structural checks, natural-language criteria
- `policies/`: EU AI Act, GDPR, an internal responsible-AI policy, a security checklist, the held-out Northwind standard
- `demo_apps/`: the four applications audited by the experiment, with planted compliance properties
- `evaluation/`: the evaluation suites and the ground truth (expected verdicts and gold evidence lines)
- `manifest.json`: SHA-256 of every file and the dataset version checked by the notebook
"""


def dataset_files() -> dict[str, bytes]:
    rels = [p.relative_to(ROOT).as_posix() for top in DIRS for p in (ROOT / top).rglob("*")
            if p.is_file() and not SKIPPED_PARTS & set(p.parts) and p.suffix != ".pyc"]
    rels += [f"evaluation/{p.name}" for p in (ROOT / "evaluation").glob("suite*.yaml")]
    # LF line endings, as a checkout on Linux would have: the same bytes whatever system builds the zip.
    return {rel: (ROOT / rel).read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8") for rel in sorted(rels)}


def version_of(hashes: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:12]


def main() -> None:
    files = dataset_files()
    hashes = {rel: hashlib.sha256(data).hexdigest() for rel, data in files.items()}
    manifest = {"name": "compliance-auditor-exp3", "version": version_of(hashes), "files": hashes}
    entries = {**files, "manifest.json": json.dumps(manifest, indent=1).encode(), "README.md": README.encode()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for rel in sorted(entries):
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))  # fixed time: identical input, identical zip
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, entries[rel])
    print(f"{OUT.relative_to(ROOT)}: {len(files)} files, {OUT.stat().st_size / 1024:.0f} KB, "
          f"dataset version {manifest['version']}")


if __name__ == "__main__":
    main()
