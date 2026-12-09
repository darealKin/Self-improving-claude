import subprocess
import sys
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "scripts" / "evolve.py"


def cli(*args, stdin=""):
    return subprocess.run([sys.executable, str(CLI), *args], input=stdin,
                          capture_output=True, text=True)


def test_propose_list_apply_undo(iso):
    t = iso["proj"] / ".claude/rules/r.md"
    out = cli("propose", "--target", str(t), "--kind", "rule", "--scope", "project",
              "--reason", "x", stdin="# R\n").stdout
    pid = out.split()[1]
    assert pid in cli("proposals").stdout
    assert "applied" in cli("apply", pid).stdout and t.exists()
    assert cli("undo").returncode == 0 and not t.exists()


def test_errors_exit_1(iso):
    assert cli("apply", "nope").returncode == 1
    assert cli("undo").returncode == 1


def test_stats_and_critic(iso):
    assert cli("critic", "--score", "7", "--task", "roblox shop", stdin="{}").returncode == 0
    assert '"critic"' in cli("stats", "--cwd", str(iso["proj"])).stdout
