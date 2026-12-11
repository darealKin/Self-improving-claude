"""Run hooks exactly as Claude Code does: subprocess + JSON on stdin."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import evolve_core as core
import pytest

HOOK = Path(__file__).resolve().parents[1] / "scripts" / "hook.py"


# CI runners (esp. Windows/macOS) start Python much slower than a dev machine
SPEED_LIMIT = 3.0 if os.environ.get("CI") else 1.0


def run(event, payload, raw=None):
    t = time.perf_counter()
    p = subprocess.run([sys.executable, str(HOOK), event],
                       input=raw if raw is not None else json.dumps(payload),
                       capture_output=True, text=True, env=os.environ.copy(), timeout=10)
    return p, time.perf_counter() - t


def ev(iso):
    return core.read_jsonl(iso["proj"] / ".claude/self-evolve/events.jsonl")


def test_prompt_logs_correction(iso):
    p, _ = run("prompt", {"prompt": "no thats wrong I told you", "cwd": str(iso["proj"]),
                          "session_id": "s1"})
    assert p.returncode == 0 and p.stdout == ""
    assert ev(iso)[0]["kind"] == "correction"


def test_prompt_ignores_normal_and_slash(iso):
    run("prompt", {"prompt": "make a shop", "cwd": str(iso["proj"])})
    run("prompt", {"prompt": "/evolve:undo no wrong", "cwd": str(iso["proj"])})
    assert ev(iso) == []


def test_tool_failure_and_repeat(iso):
    pl = {"tool_name": "Bash", "tool_input": {"command": "rojo build"},
          "error": "rojo: command not found", "cwd": str(iso["proj"])}
    run("tool-failure", pl)
    run("tool-failure", pl)
    kinds = [e["kind"] for e in ev(iso)]
    assert kinds == ["tool_error", "repeated_error"]


def test_post_tool_nonzero_exit(iso):
    run("post-tool", {"tool_name": "Bash", "tool_input": {"command": "x"},
                      "tool_response": {"exit_code": 1, "stderr": "boom"}, "cwd": str(iso["proj"])})
    run("post-tool", {"tool_name": "Bash", "tool_input": {"command": "ls"},
                      "tool_response": {"exit_code": 0, "stdout": "ok"}, "cwd": str(iso["proj"])})
    assert len(ev(iso)) == 1


def test_stop_nudges_once(iso):
    for i in range(3):
        run("prompt", {"prompt": f"no wrong again {i}", "cwd": str(iso["proj"])})
    p, _ = run("stop", {"cwd": str(iso["proj"])})
    assert "/evolve:learn" in json.loads(p.stdout)["systemMessage"]
    p2, _ = run("stop", {"cwd": str(iso["proj"])})
    assert p2.stdout == ""
    p3, _ = run("stop", {"cwd": str(iso["proj"]), "stop_hook_active": True})
    assert p3.stdout == ""


def test_session_start_injects_learnings(iso):
    (iso["home"]).mkdir(parents=True, exist_ok=True)
    (iso["home"] / "learnings.md").write_text("- user wants short answers")
    p, _ = run("session-start", {"cwd": str(iso["proj"])})
    ctx = json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "short answers" in ctx


def test_session_end_logs(iso):
    run("session-end", {"cwd": str(iso["proj"]), "session_id": "s", "reason": "exit"})
    assert ev(iso)[-1]["kind"] == "session_end"


def test_pre_tool_snapshots_managed_file(iso):
    rule = iso["proj"] / ".claude/rules/x.md"
    rule.parent.mkdir(parents=True)
    rule.write_text("old")
    run("pre-tool", {"tool_name": "Edit", "tool_input": {"file_path": str(rule)}})
    run("pre-tool", {"tool_name": "Edit", "tool_input": {"file_path": str(iso["proj"] / "a.py")}})
    assert len(core.list_snapshots()) == 1


@pytest.mark.parametrize("raw", ["", "not json", "[]", '{"prompt": 5}'])
def test_garbage_never_crashes(iso, raw):
    for e in ("prompt", "tool-failure", "stop", "session-start", "pre-tool", "bogus"):
        p, _ = run(e, None, raw=raw)
        assert p.returncode == 0


def test_disable_env(iso, monkeypatch):
    monkeypatch.setenv("SELF_EVOLVE_DISABLE", "1")
    run("prompt", {"prompt": "no wrong!!", "cwd": str(iso["proj"])})
    assert ev(iso) == []


def test_hooks_fast(iso):
    # include a big event log to make sure it stays fast
    for i in range(2000):
        core.log_event(str(iso["proj"]), "tool_error", fingerprint=str(i))
    for e, pl in [("prompt", {"prompt": "no that's wrong!!"}),
                  ("tool-failure", {"tool_name": "Bash", "error": "x"}),
                  ("stop", {}), ("session-start", {}), ("session-end", {})]:
        pl["cwd"] = str(iso["proj"])
        _, dt = run(e, pl)
        assert dt < SPEED_LIMIT, f"{e} took {dt:.2f}s"


def test_session_start_shows_next(iso):
    iso["home"].mkdir(parents=True, exist_ok=True)
    (iso["home"] / "next.md").write_text("## Next up\n1. wrap save calls")
    p, _ = run("session-start", {"cwd": str(iso["proj"])})
    assert "wrap save" in json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]


def test_interrupt_is_friction_not_error(iso):
    run("tool-failure", {"tool_name": "Bash", "tool_input": {"command": "rojo serve"},
                         "error": "Interrupted", "is_interrupt": True, "cwd": str(iso["proj"])})
    assert [e["kind"] for e in ev(iso)] == ["interrupt"]


def test_session_ends_do_not_trigger_nudge(iso):
    for i in range(5):
        run("session-end", {"cwd": str(iso["proj"]), "session_id": f"s{i}", "reason": "other"})
    p, _ = run("stop", {"cwd": str(iso["proj"])})
    assert p.stdout == ""  # 5 session_end records are not friction
