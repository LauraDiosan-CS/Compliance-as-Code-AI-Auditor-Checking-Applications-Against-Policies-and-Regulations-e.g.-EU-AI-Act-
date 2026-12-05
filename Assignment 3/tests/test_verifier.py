from compliance_auditor.agents.judge import judge_view
from compliance_auditor.evidence.workspace import Workspace
from compliance_auditor.models import Citation, CitationStats, EvidenceItem, ToolCall, Verdict
from compliance_auditor.verifier import verify_citation, verify_verdict

AUDIT_LOG = "src/talentrank/audit_log.py"


def _shown(ws, start=1, end=19):
    return [EvidenceItem(id="E1", file=AUDIT_LOG, start_line=start, end_line=end,
                         text="\n".join(ws.lines(AUDIT_LOG)[start - 1:end]), tool="read_file")]


def test_exact_quote_is_verified_and_tightened(hr_app):
    ws = Workspace(hr_app)
    cited = verify_citation(ws, Citation(file=AUDIT_LOG, start_line=17, end_line=19, quote="logger.info(json.dumps(record))"), _shown(ws))
    assert cited.verified and (cited.start_line, cited.end_line) == (19, 19)


def test_wrong_line_numbers_are_relocated(hr_app):
    ws = Workspace(hr_app)
    cited = verify_citation(ws, Citation(file=AUDIT_LOG, start_line=3, end_line=3, quote='"applicant_email": application["email"],'), _shown(ws))
    assert cited.verified and cited.start_line == 13 and cited.note.startswith("relocated")


def test_quote_outside_the_shown_evidence_is_rejected(hr_app):
    ws = Workspace(hr_app)
    cited = verify_citation(ws, Citation(file=AUDIT_LOG, start_line=19, end_line=19, quote="logger.info(json.dumps(record))"),
                            _shown(ws, 1, 10))
    assert not cited.verified


def test_invented_quote_and_unknown_file_are_rejected(hr_app):
    ws = Workspace(hr_app)
    assert not verify_citation(ws, Citation(file=AUDIT_LOG, start_line=19, end_line=19, quote="audit.write(everything)")).verified
    assert not verify_citation(ws, Citation(file="src/missing.py", start_line=1, end_line=1, quote="anything at all")).verified
    assert not verify_citation(ws, Citation(file=AUDIT_LOG, start_line=1, end_line=1, quote="}")).verified


def test_numbered_quotes_and_ellipses_are_understood(hr_app):
    ws = Workspace(hr_app)
    cited = verify_citation(ws, Citation(file=AUDIT_LOG, start_line=11, end_line=17,
                                         quote='  11 | "timestamp": ... "model_version": model_version,'), _shown(ws))
    assert cited.verified


def test_multi_line_quotes_with_json_escapes_are_understood(hr_app):
    ws = Workspace(hr_app)
    quote = 'record = {\\n        \\"timestamp\\": datetime.now(timezone.utc).isoformat(),'
    cited = verify_citation(ws, Citation(file=AUDIT_LOG, start_line=10, end_line=11, quote=quote), _shown(ws))
    assert cited.verified and (cited.start_line, cited.end_line) == (10, 11)


def test_literal_backslash_sequences_and_lines_the_judge_never_saw(tmp_path):
    (tmp_path / "mail.py").write_text('body = "\\n".join(lines)\n' + "".join(f"x{i} = {i}\n" for i in range(2, 81)),
                                      encoding="utf-8")
    ws = Workspace(tmp_path)
    lines = ws.lines("mail.py")
    assert verify_citation(ws, Citation(file="mail.py", start_line=1, end_line=1, quote=lines[0])).verified
    item = EvidenceItem(id="E1", file="mail.py", start_line=1, end_line=80, text="\n".join(lines), tool="read_file")
    shown = judge_view([item])  # an 80-line read is displayed to the judge as its first 45 lines
    assert verify_citation(ws, Citation(file="mail.py", start_line=40, end_line=40, quote=lines[39]), shown).verified
    assert not verify_citation(ws, Citation(file="mail.py", start_line=74, end_line=74, quote=lines[73]), shown).verified


def test_quotes_differing_only_in_whitespace_or_quote_marks_are_accepted(hr_app):
    ws = Workspace(hr_app)
    dropped_quotes = verify_citation(ws, Citation(file=AUDIT_LOG, start_line=15, end_line=15, quote="score: round(score, 4)"), _shown(ws))
    assert dropped_quotes.verified and dropped_quotes.start_line == 15 and "ignored" in dropped_quotes.note
    reflowed = verify_citation(ws, Citation(file=AUDIT_LOG, start_line=11, end_line=18,
                                            quote='record = {"timestamp": datetime.now(timezone.utc).isoformat(), "job_id": application["job_id"],'), _shown(ws))
    assert reflowed.verified and (reflowed.start_line, reflowed.end_line) == (10, 12)
    assert not verify_citation(ws, Citation(file=AUDIT_LOG, start_line=15, end_line=15, quote="score: round(score, 2)"), _shown(ws)).verified


def test_verdict_needs_verified_citations(hr_app):
    ws = Workspace(hr_app)
    stats = CitationStats()
    verdict = Verdict(status="compliant", method="llm", rationale="logged",
                      citations=[Citation(file=AUDIT_LOG, start_line=19, end_line=19, quote="made-up line of code")])
    checked, problems = verify_verdict(ws, verdict, shown=_shown(ws), searched=[], stats=stats)
    assert checked.citations == [] and len(problems) == 2
    assert (stats.proposed, stats.rejected) == (1, 1)


def test_gap_needs_a_documented_search(hr_app):
    ws = Workspace(hr_app)
    gap = Verdict(status="gap", method="llm", rationale="no kill switch")
    assert verify_verdict(ws, gap, shown=[], searched=[])[1]
    assert not verify_verdict(ws, gap, shown=[], searched=[ToolCall(tool="grep", args={"pattern": "kill"}, summary="0")])[1]
