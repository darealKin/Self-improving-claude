"""scripts/py.sh must find Python under any name and never break a session."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PY_SH = ROOT / "scripts" / "py.sh"
SH = shutil.which("sh")
pytestmark = pytest.mark.skipif(not SH, reason="needs sh")
# CI runners (esp. Windows/macOS) start Python much slower than a dev machine
SPEED_LIMIT = 3.0 if os.environ.get("CI") else 1.0


def fake_path(tmp_path, names):
    """PATH containing only the given python names (+ basic shell tools)."""
    b = tmp_path / "bin"
    b.mkdir()
    for n in names:
        (b / n).symlink_to(sys.executable)
    for tool in ("dirname", "uname"):
        t = shutil.which(tool)
        if t:
            (b / tool).symlink_to(t)
    return str(b)


def run(path, *args, payload="{}"):
    env = dict(os.environ, PATH=path)
    return subprocess.run([SH, str(PY_SH), *args], input=payload, text=True,
                          capture_output=True, env=env, timeout=10)


@pytest.mark.skipif(os.name == "nt", reason="symlinks")
def test_only_python_named_python(iso, tmp_path):
    p = run(fake_path(tmp_path, ["python"]), "hook.py", "prompt",
            payload=json.dumps({"prompt": "no that's wrong!!", "cwd": str(iso["proj"])}))
    assert p.returncode == 0, p.stderr
    assert (iso["proj"] / ".claude/self-evolve/events.jsonl").exists()


@pytest.mark.skipif(os.name == "nt", reason="symlinks")
def test_no_python_never_breaks(tmp_path):
    p = run(fake_path(tmp_path, []), "hook.py", "prompt")
    assert p.returncode == 0 and "Python 3.8+ not found" in p.stderr


def test_cli_through_launcher(iso):
    p = run(os.environ["PATH"], "evolve.py", "doctor", "--cwd", str(iso["proj"]))
    assert p.returncode == 0 and "hooks.json valid" in p.stdout


def test_launcher_fast(iso):
    t = time.perf_counter()
    run(os.environ["PATH"], "hook.py", "stop", payload=json.dumps({"cwd": str(iso["proj"])}))
    assert time.perf_counter() - t < SPEED_LIMIT


def test_hooks_json_uses_launcher():
    hooks = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]
    cmds = [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]]
    assert cmds and all(("py.sh" in c or "skill_filter.sh" in c) and "python3" not in c for c in cmds)


def test_skill_filter_skips_normal_reads(iso, tmp_path):
    import time as _t
    f = ROOT / "scripts" / "skill_filter.sh"
    normal = json.dumps({"tool_name": "Read", "tool_input": {"file_path": "/x/main.py"}, "cwd": str(iso["proj"])})
    # deterministic (no timing): fake pythons on PATH leave a marker if anything starts one
    fake = iso["proj"] / "fakebin"
    fake.mkdir()
    marker = iso["proj"] / "python-was-started"
    for name in ("python3", "python", "py"):
        (fake / name).write_text(f'#!/bin/sh\ntouch "{marker.as_posix()}"\n')
        (fake / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"}
    p = subprocess.run([SH, str(f)], input=normal, text=True, capture_output=True, env=env, timeout=10)
    assert p.returncode == 0 and not marker.exists()
    sk = iso["proj"] / ".claude/skills/a/SKILL.md"
    sk.parent.mkdir(parents=True)
    sk.write_text("x")
    subprocess.run([SH, str(f)], input=json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(sk)},
                   "cwd": str(iso["proj"]), "session_id": "s"}), text=True, capture_output=True, timeout=10)
    import evolve_core as core
    assert str(sk.resolve()) in core.load_json(core.skills_registry(), {})


def test_every_hooks_json_command_really_runs(iso):
    """Run each command string exactly as Claude Code would (bash, CLAUDE_PLUGIN_ROOT set)."""
    bash = shutil.which("bash")
    if not bash:
        pytest.skip("needs bash")
    hooks = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(ROOT))
    payload = json.dumps({"cwd": str(iso["proj"]), "session_id": "s", "prompt": "hi",
                          "tool_name": "Skill", "tool_input": {"skill": "x"}})
    for event, groups in hooks.items():
        for g in groups:
            for h in g["hooks"]:
                p = subprocess.run([bash, "-c", h["command"]], input=payload, text=True,
                                   capture_output=True, env=env, timeout=10)
                assert p.returncode == 0, f"{event}: {p.stderr}"
                assert "No such file" not in p.stderr and "not found" not in p.stderr, f"{event}: {p.stderr}"
