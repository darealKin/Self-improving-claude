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
    assert time.perf_counter() - t < 1.0


def test_hooks_json_uses_launcher():
    hooks = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]
    cmds = [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]]
    assert cmds and all("py.sh" in c and "python3" not in c for c in cmds)
