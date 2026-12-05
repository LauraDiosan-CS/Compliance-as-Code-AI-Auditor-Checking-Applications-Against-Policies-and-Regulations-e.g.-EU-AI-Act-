"""Command line interface: `compliance-auditor audit --policy P --app A`."""

from __future__ import annotations

import argparse
import os
import platform
import stat
import sys
from pathlib import Path

import requests

from . import __version__
from .config import AuditSettings
from .llm import create_llm
from .models import STATUSES

OPA_URL = "https://openpolicyagent.org/downloads/latest/{asset}"


def _load_dotenv(path: Path = Path(".env")) -> None:
    """Credentials for LLM backends may live in a local, git-ignored .env file (KEY=VALUE lines)."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _settings_arguments(parser: argparse.ArgumentParser) -> None:
    defaults = AuditSettings()
    parser.add_argument("--transcript", help="append every LLM prompt and reply to this JSONL file (audit trail)")
    parser.add_argument("--max-steps", type=int, default=defaults.max_steps, help="investigator tool calls per round")
    parser.add_argument("--max-attempts", type=int, default=defaults.max_attempts, help="investigation rounds per requirement")
    parser.add_argument("--no-critic", action="store_true", help="disable the Critic agent")
    parser.add_argument("--critic-all", action="store_true", help="also criticise non-compliant verdicts (default: compliant only)")
    parser.add_argument("--analyst-batch", type=int, default=defaults.analyst_batch, help="policy clauses per analyst call")
    parser.add_argument("--think", action="store_true", help="let reasoning models think before judging")


def _settings(args: argparse.Namespace) -> AuditSettings:
    return AuditSettings(max_steps=args.max_steps, max_attempts=args.max_attempts, critic=not args.no_critic,
                         critic_all=args.critic_all, analyst_batch=args.analyst_batch, think_judge=args.think)


def _cmd_audit(args: argparse.Namespace) -> int:
    from .orchestrator import Auditor
    from .report import write_reports

    fail_on = {s.strip() for s in args.fail_on.split(",") if s.strip()}
    unknown = fail_on - set(STATUSES)
    if unknown:
        raise SystemExit(f"--fail-on: unknown status(es) {sorted(unknown)}; use {', '.join(STATUSES)}")
    llm = create_llm(args.llm, transcript=args.transcript)
    log = (lambda message: None) if args.quiet else print
    report = Auditor(args.policy, args.app, llm=llm, settings=_settings(args), rules_dirs=args.rules, log=log).run()
    written = write_reports(report, args.out, tuple(f.strip() for f in args.formats.split(",")))
    s = report.summary
    print(f"{report.app['name']} vs {report.policy['name']}: {s['findings']} finding(s) "
          f"({s['non_compliant']} non-compliant, {s['gap']} gap), {s['compliant']} compliant, "
          f"{s['review_required']} to review, {s['not_applicable']} n/a, {s['not_assessed']} not assessed; "
          f"risk tier {report.profile.risk_tier}; {report.seconds:.1f}s")
    for kind, path in written.items():
        print(f"  {kind}: {path}")
    failing = [r for r in report.results if r.verdict.status in fail_on]
    if failing:
        print(f"Compliance gate failed: {len(failing)} requirement(s) with status in {sorted(fail_on)}")
        return 2
    return 0


def _cmd_evaluate(args: argparse.Namespace) -> int:
    from .eval import run_suite

    llm = create_llm(args.llm, transcript=args.transcript)
    metrics = run_suite(args.suite, args.out, llm=llm, settings=_settings(args), label=args.label or args.llm,
                        case_filter=args.cases, log=(lambda m: None) if args.quiet else print)
    print(f"accuracy {metrics['accuracy']:.3f} | macro-F1 {metrics['macro_f1']:.3f} | findings F1 "
          f"{metrics['findings']['f1']:.3f} | evidence line recall {metrics['evidence_line_recall']:.3f} | "
          f"{metrics['llm_calls']} LLM calls | {metrics['seconds']:.0f}s -> {Path(args.out) / 'metrics.md'}")
    if args.min_accuracy is not None and metrics["accuracy"] < args.min_accuracy:
        print(f"Regression gate failed: accuracy {metrics['accuracy']:.3f} < {args.min_accuracy}")
        return 2
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    from .eval import compare_markdown

    table = compare_markdown(args.metrics)
    if args.out:
        Path(args.out).write_text(table, encoding="utf-8")
    print(table)
    return 0


def _cmd_rules(args: argparse.Namespace) -> int:
    from .rules import RuleCatalog, find_opa

    catalog = RuleCatalog.load(args.rules)
    print(f"{len(catalog)} rules; OPA: {find_opa() or 'not found (run compliance-auditor setup-opa)'}")
    for rule in catalog.rules.values():
        print(f"  {rule.id:36s} {rule.type:5s} {rule.title}")
    return 0


def _cmd_inspect_policy(args: argparse.Namespace) -> int:
    from .agents.common import AgentContext
    from .agents.policy_analyst import analyse_policy
    from .policy import load_policy

    policy = load_policy(args.policy)
    print(f"{policy.title} [{policy.format}], {len(policy.clauses)} clauses, sha256 {policy.sha256[:16]}")
    # The Policy Analyst only needs the LLM (or none, for the keyword fallback), not an application.
    ctx = AgentContext(ws=None, index=None, iac=None, catalog=None, rules=None, llm=create_llm(args.llm), log=print)
    for req in analyse_policy(ctx, policy):
        print(f"  {req.id:16s} {req.kind:11s} applies_to={req.applies_to} rules={req.rule_ids} ({req.derived_by})\n      {req.text}")
    return 0


def _cmd_setup_opa(args: argparse.Namespace) -> int:
    system, machine = platform.system().lower(), platform.machine().lower()
    arch = "arm64" if machine in ("arm64", "aarch64") else "amd64"
    asset = {"windows": "opa_windows_amd64.exe", "linux": f"opa_linux_{arch}_static", "darwin": f"opa_darwin_{arch}"}[system]
    dest = Path(args.dest) / ("opa.exe" if system == "windows" else "opa")
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = OPA_URL.format(asset=asset)
    print(f"Downloading {url} -> {dest}")
    # requests checks TLS against certifi's CA bundle; urllib uses the system store, which on some Windows machines
    # lacks the root certificate of the download host (CERTIFICATE_VERIFY_FAILED).
    partial = dest.with_name(dest.name + ".part")
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        with partial.open("wb") as out:
            for chunk in response.iter_content(chunk_size=1 << 20):
                out.write(chunk)
    partial.replace(dest)
    dest.chmod(dest.stat().st_mode | stat.S_IEXEC)
    print("OPA installed. The auditor finds it automatically in tools/ (or set OPA_PATH).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="compliance-auditor", description="Compliance-as-Code AI auditor: policy in, auditable report out.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    audit = sub.add_parser("audit", help="audit an application against a policy")
    audit.add_argument("--policy", required=True, help="policy file (.md/.txt regulation or policy, .yaml/.json checklist)")
    audit.add_argument("--app", required=True, help="directory of the application to audit")
    audit.add_argument("--out", default="reports", help="output directory (default: reports/)")
    audit.add_argument("--llm", default="none", help="none | ollama:<model> | openai:<model> | azure:<deployment> | hf:<model>")
    audit.add_argument("--rules", action="append", help="rule directory (repeatable; default: the repository rules/)")
    audit.add_argument("--formats", default="json,md,html")
    audit.add_argument("--fail-on", default="", help="exit with code 2 if a requirement has one of these statuses, e.g. non_compliant,gap")
    audit.add_argument("--quiet", action="store_true")
    _settings_arguments(audit)
    audit.set_defaults(handler=_cmd_audit)

    evaluate = sub.add_parser("evaluate", help="run the evaluation suite against the ground truth")
    evaluate.add_argument("--suite", default="evaluation/suite.yaml")
    evaluate.add_argument("--out", required=True)
    evaluate.add_argument("--llm", default="none")
    evaluate.add_argument("--label", help="name of this run in metrics and comparisons")
    evaluate.add_argument("--cases", help="only cases whose 'app/policy' name contains this text")
    evaluate.add_argument("--min-accuracy", type=float, help="exit with code 2 below this verdict accuracy (CI gate)")
    evaluate.add_argument("--quiet", action="store_true")
    _settings_arguments(evaluate)
    evaluate.set_defaults(handler=_cmd_evaluate)

    compare = sub.add_parser("compare", help="compare metrics.json files of several evaluation runs")
    compare.add_argument("metrics", nargs="+")
    compare.add_argument("--out")
    compare.set_defaults(handler=_cmd_compare)

    rules = sub.add_parser("rules", help="list the rule catalog")
    rules.add_argument("--rules", action="append")
    rules.set_defaults(handler=_cmd_rules)

    inspect = sub.add_parser("inspect-policy", help="show the clauses and requirements extracted from a policy")
    inspect.add_argument("--policy", required=True)
    inspect.add_argument("--llm", default="none")
    inspect.set_defaults(handler=_cmd_inspect_policy)

    setup = sub.add_parser("setup-opa", help="download the Open Policy Agent binary into tools/")
    setup.add_argument("--dest", default="tools")
    setup.set_defaults(handler=_cmd_setup_opa)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    _load_dotenv()
    args = build_parser().parse_args(argv)
    return args.handler(args)
