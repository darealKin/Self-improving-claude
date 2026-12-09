import json
import subprocess
import sys
from pathlib import Path

import evolve_core as core

HOOK = Path(__file__).resolve().parents[1] / "scripts/hook.py"


def _hook(event, payload):
    r = subprocess.run([sys.executable, str(HOOK), event], input=json.dumps(payload),
                       capture_output=True, text=True)
    return json.loads(r.stdout) if r.stdout.strip() else {}


def _friction(proj, n=3):
    for i in range(n):
        core.log_event(str(proj), "correction", text=f"no, wrong {i}", session="s")


def test_default_off_and_toggle(iso):
    assert core.get_settings()["auto"] is False
    assert core.set_setting("auto", True)["auto"] is True


def test_stop_nudges_when_off(iso):
    _friction(iso["proj"])
    out = _hook("stop", {"cwd": str(iso["proj"])})
    assert "systemMessage" in out and "decision" not in out


def test_stop_blocks_to_learn_when_on(iso):
    core.set_setting("auto", True)
    _friction(iso["proj"])
    out = _hook("stop", {"cwd": str(iso["proj"])})
    assert out["decision"] == "block" and "/evolve:learn" in out["reason"]
    # second stop (already continuing) must not loop
    assert _hook("stop", {"cwd": str(iso["proj"]), "stop_hook_active": True}) == {}
    assert _hook("stop", {"cwd": str(iso["proj"])}) == {}


def test_session_start_includes_guide_only_when_on(iso):
    out = _hook("session-start", {"cwd": str(iso["proj"])})
    assert "auto mode" not in json.dumps(out)
    core.set_setting("auto", True)
    out = _hook("session-start", {"cwd": str(iso["proj"])})
    assert "auto mode is ON" in out["hookSpecificOutput"]["additionalContext"]


def test_subagent_gets_learnings(iso):
    core.global_home().mkdir(parents=True, exist_ok=True)
    (core.global_home() / "learnings.md").write_text("- use task.wait\n")
    out = _hook("subagent-start", {"cwd": str(iso["proj"])})
    ho = out["hookSpecificOutput"]
    assert ho["hookEventName"] == "SubagentStart" and "task.wait" in ho["additionalContext"]


def test_long_learnings_keep_newest_and_warn(iso):
    core.global_home().mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"- old lesson {i}" for i in range(400)) + "\n- NEWEST lesson\n"
    (core.global_home() / "learnings.md").write_text(body)
    ctx = _hook("session-start", {"cwd": str(iso["proj"])})["hookSpecificOutput"]["additionalContext"]
    assert "NEWEST lesson" in ctx and "/evolve:review" in ctx and "old lesson 0\n" not in ctx
