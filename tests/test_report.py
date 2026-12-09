import json
import os
import subprocess
import sys
from pathlib import Path

import evolve_core as core

ROOT = Path(__file__).resolve().parents[1]


def boom():
    raise ValueError(f"bad file {Path.home()}/secret/x.txt for me@example.com tok_" + "a" * 40)


def test_record_scrubs_and_groups(iso):
    for _ in range(3):
        try:
            boom()
        except ValueError as e:
            core.record_plugin_error("hook:prompt", e)
    rep = core.build_report()
    assert rep["count"] == 3 and rep["groups"] == 1
    assert "×3" in rep["body"] and "ValueError" in rep["title"]
    assert str(Path.home()) not in rep["body"] or str(Path.home()) == "/"
    assert "me@example.com" not in rep["body"] and "a" * 40 not in rep["body"]
    assert rep["url"].startswith("https://github.com/darealKin/Self-improving-claude/issues/new")
    core.mark_reported()
    assert core.build_report()["count"] == 0


def test_hook_crash_is_logged_and_announced(iso):
    env = dict(os.environ)
    hook = ROOT / "scripts" / "hook.py"
    # force a crash inside a handler: cwd must be a string; a list breaks Path()
    subprocess.run([sys.executable, str(hook), "tool-failure"],
                   input=json.dumps({"error": "x", "tool_name": "Bash", "cwd": ["not", "a", "path"]}),
                   text=True, capture_output=True, env=env)
    assert core.unreported_errors(), "crash should be recorded"
    out = subprocess.run([sys.executable, str(hook), "session-start"], input="{}",
                         text=True, capture_output=True, env=env).stdout
    assert "/evolve:report" in json.loads(out)["hookSpecificOutput"]["additionalContext"]
