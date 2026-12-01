"""Evaluation of audit reports against ground truth (Experiment 3).

Metrics:
- verdict accuracy and macro-F1 over statuses (a verdict listed in `accept` counts as correct)
- finding detection (non_compliant or gap) precision / recall / F1, applicability precision / recall
- evidence recall: correct compliant / non-compliant verdicts whose verified citations hit the gold file / line (±3)
- citation precision and hallucination rate of LLM-proposed citations (from the Citation Verifier)
- risk-tier and profile-flag accuracy, coverage, LLM cost and time
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Callable

import yaml

from ..config import AuditSettings
from ..llm import LLM
from ..models import FINDING_STATUSES, PROFILE_FLAGS, STATUSES, AuditReport, Citation, RequirementResult
from ..orchestrator import Auditor
from ..report import write_reports

SEVERITY = ["non_compliant", "gap", "insufficient_evidence", "compliant", "not_assessed", "not_applicable"]


def norm_clause(clause_id: str) -> str:
    text = clause_id.split("#", 1)[0].strip().lower().replace("article", "art")
    text = re.sub(r"\s+", "", text)
    return re.sub(r"^art\.?", "art", text)


def match_clause(key: str, results: list[RequirementResult]) -> list[RequirementResult]:
    """Requirements derived from a ground-truth clause: exact id, finer ids (14(4) -> 14(4)(d)) or a coarser id."""
    target = norm_clause(key)
    ids = [(norm_clause(r.requirement.clause_id), r) for r in results]
    exact = [r for cid, r in ids if cid == target]
    if exact:
        return exact
    finer = [r for cid, r in ids if cid.startswith(target) and cid[len(target):len(target) + 1] in ("(", "")]
    if finer:
        return finer
    return [r for cid, r in ids if target.startswith(cid) and target[len(cid):len(cid) + 1] == "("]


def aggregate(statuses: list[str]) -> str:
    return min(statuses, key=SEVERITY.index) if statuses else "missing"


def evidence_hit(citations: list[Citation], gold: list[str], tolerance: int = 3) -> tuple[bool, bool]:
    file_hit = line_hit = False
    for citation in citations:
        for ref in gold:
            file, _, line = ref.partition(":")
            if citation.file != file:
                continue
            file_hit = True
            if not line or citation.start_line - tolerance <= int(line) <= citation.end_line + tolerance:
                line_hit = True
    return file_hit, line_hit


def score_report(report: AuditReport, truth: dict, policy_name: str) -> list[dict]:
    rows = []
    for key, spec in (truth["policies"].get(policy_name) or {}).items():
        matched = match_clause(key, report.results)
        predicted = aggregate([r.verdict.status for r in matched])
        accept = {spec["status"], *spec.get("accept", [])}
        correct = predicted in accept
        gold = spec.get("evidence") or []
        citations = [c for r in matched for c in r.verdict.citations if c.verified]
        file_hit, line_hit = evidence_hit(citations, gold) if gold else (None, None)
        rows.append({
            "case": f"{report.app['name']}/{policy_name}", "clause": key, "expected": spec["status"],
            "accept": sorted(accept), "predicted": predicted, "adjusted": spec["status"] if correct else predicted,
            "correct": correct, "file_hit": file_hit, "line_hit": line_hit,
            "methods": sorted({r.verdict.method for r in matched}),
        })
    return rows


def _prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4), "support": tp + fn}


def _binary(rows: list[dict], positive: Callable[[str], bool]) -> dict:
    tp = sum(positive(r["expected"]) and positive(r["adjusted"]) for r in rows)
    fp = sum(not positive(r["expected"]) and positive(r["adjusted"]) for r in rows)
    fn = sum(positive(r["expected"]) and not positive(r["adjusted"]) for r in rows)
    return _prf(tp, fp, fn)


def compute_metrics(rows: list[dict], reports: list[AuditReport], truths: dict[str, dict]) -> dict:
    labels = [label for label in STATUSES if any(r["expected"] == label or r["adjusted"] == label for r in rows)]
    per_label = {label: _binary(rows, lambda s, label=label: s == label) for label in labels}
    # Evidence recall: correct compliant / non-compliant verdicts only (other statuses never carry citations).
    evidence_rows = [r for r in rows if r["file_hit"] is not None and r["correct"] and r["predicted"] in ("compliant", "non_compliant")]
    stats = Counter()
    for report in reports:
        for result in report.results:
            stats.update(result.citation_stats.model_dump())
    seen_apps, tier_hits, flag_hits, flag_total = set(), 0, 0, 0
    for report in reports:
        name = report.app["name"]
        if name in seen_apps or name not in truths:
            continue
        seen_apps.add(name)
        truth = truths[name]
        tier_hits += report.profile.risk_tier == truth["risk_tier"]
        for flag in PROFILE_FLAGS:
            if flag in truth.get("flags", {}):
                flag_total += 1
                flag_hits += bool(report.profile.flags.get(flag)) == bool(truth["flags"][flag])
    audited = [r for rep in reports for r in rep.results if r.verdict.method not in ("applicability", "halt")]
    calls = sum(rep.usage.calls for rep in reports)
    return {
        "clauses": len(rows),
        "matched": round(sum(r["predicted"] != "missing" for r in rows) / max(1, len(rows)), 4),
        "accuracy": round(sum(r["correct"] for r in rows) / max(1, len(rows)), 4),
        "macro_f1": round(sum(m["f1"] for m in per_label.values()) / max(1, len(per_label)), 4),
        "per_label": per_label,
        "findings": _binary(rows, lambda s: s in FINDING_STATUSES),
        "applicability": _binary(rows, lambda s: s == "not_applicable"),
        "insufficient_rate": round(sum(r["predicted"] == "insufficient_evidence" for r in rows) / max(1, len(rows)), 4),
        "evidence_file_recall": round(sum(bool(r["file_hit"]) for r in evidence_rows) / max(1, len(evidence_rows)), 4),
        "evidence_line_recall": round(sum(bool(r["line_hit"]) for r in evidence_rows) / max(1, len(evidence_rows)), 4),
        "evidence_rows": len(evidence_rows),
        "citations": {
            **{k: stats.get(k, 0) for k in ("proposed", "verified", "relocated", "rejected")},
            "precision": round(stats["verified"] / stats["proposed"], 4) if stats["proposed"] else None,
            "hallucination_rate": round(stats["rejected"] / stats["proposed"], 4) if stats["proposed"] else None,
        },
        "risk_tier_accuracy": round(tier_hits / max(1, len(seen_apps)), 4),
        "profile_flag_accuracy": round(flag_hits / max(1, flag_total), 4),
        "predicted_distribution": dict(Counter(r["predicted"] for r in rows)),
        "llm_calls": calls,
        "llm_calls_per_audited_requirement": round(calls / max(1, len(audited)), 2),
        "prompt_tokens": sum(rep.usage.prompt_tokens for rep in reports),
        "completion_tokens": sum(rep.usage.completion_tokens for rep in reports),
        "fallbacks": dict(sum((Counter(rep.usage.fallbacks_by_agent) for rep in reports), Counter())),
        "seconds": round(sum(rep.seconds for rep in reports), 1),
    }


def _case_table(rows: list[dict], reports: list[AuditReport]) -> list[str]:
    out = ["| Case | Clauses | Accuracy | Findings F1 | LLM calls | Time (s) |", "| --- | --- | --- | --- | --- | --- |"]
    for report in reports:
        case = f"{report.app['name']}/{report.policy['name']}"
        case_rows = [r for r in rows if r["case"] == case]
        accuracy = sum(r["correct"] for r in case_rows) / max(1, len(case_rows))
        f1 = _binary(case_rows, lambda s: s in FINDING_STATUSES)["f1"]
        out.append(f"| {case} | {len(case_rows)} | {accuracy:.3f} | {f1:.3f} | {report.usage.calls} | {report.seconds:.0f} |")
    return out


def metrics_markdown(label: str, metrics: dict, rows: list[dict], reports: list[AuditReport]) -> str:
    m, c = metrics, metrics["citations"]
    out = [
        f"# Evaluation: {label}", "",
        "| Metric | Value |", "| --- | --- |",
        f"| Ground-truth clauses | {m['clauses']} (matched {m['matched']:.1%}) |",
        f"| Verdict accuracy | {m['accuracy']:.3f} |",
        f"| Macro-F1 (statuses) | {m['macro_f1']:.3f} |",
        f"| Finding detection P / R / F1 | {m['findings']['precision']:.3f} / {m['findings']['recall']:.3f} / {m['findings']['f1']:.3f} |",
        f"| Applicability P / R | {m['applicability']['precision']:.3f} / {m['applicability']['recall']:.3f} |",
        f"| Insufficient-evidence rate | {m['insufficient_rate']:.3f} |",
        f"| Evidence recall file / line (n={m['evidence_rows']}) | {m['evidence_file_recall']:.3f} / {m['evidence_line_recall']:.3f} |",
        f"| LLM citations proposed / verified / relocated / rejected | {c['proposed']} / {c['verified']} / {c['relocated']} / {c['rejected']} |",
        f"| Citation precision / hallucination rate | {c['precision'] if c['precision'] is not None else '-'} / {c['hallucination_rate'] if c['hallucination_rate'] is not None else '-'} |",
        f"| Risk tier accuracy / profile flag accuracy | {m['risk_tier_accuracy']:.3f} / {m['profile_flag_accuracy']:.3f} |",
        f"| LLM calls (per audited requirement) | {m['llm_calls']} ({m['llm_calls_per_audited_requirement']}) |",
        f"| Tokens prompt / completion | {m['prompt_tokens']} / {m['completion_tokens']} |",
        f"| Deterministic fallbacks | {json.dumps(m['fallbacks'])} |",
        f"| Total time | {m['seconds']:.0f} s |",
        "", "## Per status", "", "| Status | Precision | Recall | F1 | Support |", "| --- | --- | --- | --- | --- |",
    ]
    out += [f"| {label} | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | {v['support']} |" for label, v in m["per_label"].items()]
    out += ["", "## Per case", "", *_case_table(rows, reports), "", "## Errors", "",
            "| Case | Clause | Expected (accepted) | Predicted | Method |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {r['case']} | {r['clause']} | {', '.join(r['accept'])} | {r['predicted']} | {', '.join(r['methods'])} |"
            for r in rows if not r["correct"]]
    return "\n".join(out) + "\n"


def run_suite(
    suite_path: str | Path,
    out_dir: str | Path,
    *,
    llm: LLM | None = None,
    settings: AuditSettings | None = None,
    label: str = "run",
    case_filter: str | None = None,
    log: Callable[[str], None] = print,
) -> dict:
    suite_path = Path(suite_path).resolve()
    suite = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    root = (suite_path.parent / suite.get("root", "..")).resolve()
    truth_dir = (suite_path.parent / suite.get("ground_truth", "ground_truth")).resolve()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    truths: dict[str, dict] = {}
    rows, reports = [], []
    for case in suite["cases"]:
        app, policy = root / case["app"], root / case["policy"]
        name = f"{app.name}/{policy.stem}"
        if case_filter and case_filter not in name:
            continue
        log(f"=== {name}")
        truths.setdefault(app.name, yaml.safe_load((truth_dir / f"{app.name}.yaml").read_text(encoding="utf-8")))
        report = Auditor(policy, app, llm=llm, settings=settings, log=log).run()
        write_reports(report, out / "reports")
        reports.append(report)
        rows += score_report(report, truths[app.name], policy.stem)
        done = [r for r in rows if r["case"] == name]
        log(f"    accuracy {sum(r['correct'] for r in done) / max(1, len(done)):.3f} on {len(done)} clauses, {report.seconds:.0f}s")
    metrics = compute_metrics(rows, reports, truths)
    metrics["label"] = label
    metrics["llm"] = f"{llm.backend.name}:{llm.backend.model}" if llm else "none"
    metrics["settings"] = (settings or AuditSettings()).as_dict()
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (out / "rows.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (out / "metrics.md").write_text(metrics_markdown(label, metrics, rows, reports), encoding="utf-8")
    return metrics


def compare_markdown(paths: list[str | Path]) -> str:
    runs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in paths]
    header = "| Metric | " + " | ".join(r.get("label", Path(p).parent.name) for r, p in zip(runs, paths)) + " |"
    out = [header, "| --- |" + " --- |" * len(runs)]

    def row(name, getter):
        values = []
        for run in runs:
            try:
                value = getter(run)
            except (KeyError, TypeError):
                value = None
            values.append("-" if value is None else (f"{value:.3f}" if isinstance(value, float) else str(value)))
        out.append(f"| {name} | " + " | ".join(values) + " |")

    row("LLM", lambda r: r["llm"])
    row("Verdict accuracy", lambda r: r["accuracy"])
    row("Macro-F1", lambda r: r["macro_f1"])
    row("Finding precision", lambda r: r["findings"]["precision"])
    row("Finding recall", lambda r: r["findings"]["recall"])
    row("Finding F1", lambda r: r["findings"]["f1"])
    row("Insufficient-evidence rate", lambda r: r["insufficient_rate"])
    row("Evidence recall (file)", lambda r: r["evidence_file_recall"])
    row("Evidence recall (line)", lambda r: r["evidence_line_recall"])
    row("Citation precision", lambda r: r["citations"]["precision"])
    row("Hallucination rate", lambda r: r["citations"]["hallucination_rate"])
    row("Risk tier accuracy", lambda r: r["risk_tier_accuracy"])
    row("LLM calls", lambda r: r["llm_calls"])
    row("Time (s)", lambda r: r["seconds"])
    return "\n".join(out) + "\n"
