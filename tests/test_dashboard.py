import subprocess
import sys
from pathlib import Path

import evolve_core as core

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "dashboard.py"


def test_empty_dashboard_renders(iso, tmp_path):
    out = tmp_path / "d.html"
    r = subprocess.run([sys.executable, str(SCRIPT), "--out", str(out), "--cwd", str(iso["proj"])],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    h = out.read_text()
    assert "<!DOCTYPE html>" in h and "No friction captured" in h and "http" not in h.split("<body>")[1]


def test_dashboard_with_data_and_escaping(iso, tmp_path):
    cwd = str(iso["proj"])
    core.log_event(cwd, "correction", domain="<script>alert(1)</script>")
    core.log_event(cwd, "tool_error")
    d = core.dashboard_data(cwd)
    assert d["friction_total"] == 2 and len(d["per_day"]) == 14
    import dashboard
    h = dashboard.render(d)
    assert "<script>alert(1)</script>" not in h and "&lt;script&gt;" in h
    assert 'data-tip=' in h and "Table view" in h and "prefers-color-scheme:dark" in h


def test_dashboard_shows_lessons(iso):
    import dashboard
    core.global_home().mkdir(parents=True, exist_ok=True)
    (core.global_home() / "learnings.md").write_text("- [G1] use task.wait instead of wait\n")
    core.log_citations("(G1)", "s")
    html = dashboard.render(core.dashboard_data(str(iso["proj"])))
    assert "use task.wait" in html and "Times used" in html
