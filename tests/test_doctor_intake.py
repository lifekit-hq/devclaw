"""#1084: doctor reports the intake mode."""

from types import SimpleNamespace

from devclaw.doctor import Verdict, run_doctor
from devclaw.doctor.checks import check_intake


def test_doctor_reports_the_intake_mode(monkeypatch):
    monkeypatch.delenv("DEVCLAW_LEGACY_INTAKE", raising=False)
    (f,) = check_intake(None, None)
    assert f.verdict is Verdict.OK and "planner only" in f.evidence
    monkeypatch.setenv("DEVCLAW_LEGACY_INTAKE", "1")
    (f,) = check_intake(None, None)
    assert f.verdict is Verdict.WARN and "legacy" in f.evidence
    ids = [x.check_id for x in run_doctor(SimpleNamespace(
        global_pause=lambda: (0, ""), list_goals=lambda open_only=False: [],
        db_size_bytes=lambda: 0, db_path="x"), SimpleNamespace(list=lambda: [])).findings]
    assert "intake" in ids
