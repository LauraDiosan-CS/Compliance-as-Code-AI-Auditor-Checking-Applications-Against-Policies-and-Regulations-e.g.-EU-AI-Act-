import os
import subprocess

import pytest

from compliance_auditor.agents.investigator import select_evidence
from compliance_auditor.evidence.iac import parse_iac
from compliance_auditor.evidence.search import ChunkIndex
from compliance_auditor.evidence.tools import EvidenceLedger, Toolbox
from compliance_auditor.evidence.workspace import Workspace


def _toolbox(app):
    ws = Workspace(app)
    return Toolbox(ws, ChunkIndex(ws), parse_iac(ws), EvidenceLedger())


def test_grep_registers_context_windows_as_evidence(hr_app):
    toolbox = _toolbox(hr_app)
    observation, items, call = toolbox.run("grep", {"pattern": "retention_in_days", "path": "infra/"})
    assert call.summary == "1 matching lines in 1 files"
    assert items[0].file == "infra/main.tf" and items[0].start_line == 72 and "[E1] infra/main.tf:74" in observation


def test_read_file_recovers_from_an_absurd_start_line(hr_app):
    toolbox = _toolbox(hr_app)
    observation, items, _ = toolbox.run("read_file", {"path": "src/talentrank/audit_log.py", "start": 10**15, "end": 0})
    assert items and items[0].start_line == 1 and "logger.info(json.dumps(record))" in observation


def test_bad_tool_arguments_become_observations_not_crashes(hr_app):
    toolbox = _toolbox(hr_app)
    assert toolbox.run("read_file", {"path": "../outside.txt"})[0].startswith("error")
    assert toolbox.run("delete_everything", {})[0].startswith("error")
    assert toolbox.run("grep", {"pattern": "(unbalanced"})[2].summary.endswith("files")  # invalid regex is escaped


def test_links_leading_outside_the_application_are_skipped(tmp_path):
    app, outside = tmp_path / "app", tmp_path / "outside"
    app.mkdir()
    outside.mkdir()
    (app / "README.md").write_text("# app\n", encoding="utf-8")
    (outside / "notes.md").write_text("private notes\n", encoding="utf-8")
    try:
        (app / "notes.md").symlink_to(outside / "notes.md")
    except OSError:  # Windows without symlink rights: a directory junction needs none
        made = os.name == "nt" and subprocess.run(["cmd", "/c", "mklink", "/J", str(app / "shared"), str(outside)],
                                                  capture_output=True).returncode == 0
        if not made:
            pytest.skip("cannot create a link here")
    ws = Workspace(app)
    assert ws.files == ["README.md"]
    ChunkIndex(ws)  # reads every file of the workspace


def test_selection_prefers_ranked_chunks_over_generic_grep_hits(hr_app):
    toolbox = _toolbox(hr_app)
    toolbox.run("grep", {"pattern": "model|version"})          # many generic hits
    toolbox.run("search_docs", {"query": "decision log timestamp model version"})
    ledger = toolbox.ledger
    selected = select_evidence(ledger, [], max_items=3, max_chars=10_000, seeded=len(ledger.items))
    assert selected[0].tool == "search_docs" and selected[0].file == "src/talentrank/audit_log.py"


def test_selection_honours_what_the_agent_chose_or_mentioned(hr_app):
    toolbox = _toolbox(hr_app)
    toolbox.run("search_docs", {"query": "rejection threshold"})
    ledger = toolbox.ledger
    last = list(ledger.items)[-1]
    assert [i.id for i in select_evidence(ledger, [last, "E999"], max_items=8, max_chars=10_000, seeded=len(ledger.items))] == [last]
    mentioned = select_evidence(ledger, [], max_items=8, max_chars=10_000, seeded=len(ledger.items), mentioned=[last])
    assert mentioned[0].id == last
