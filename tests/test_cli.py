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
    assert cli("critic", "--score", "7", "--task", "web shop", stdin="{}").returncode == 0
    assert '"critic"' in cli("stats", "--cwd", str(iso["proj"])).stdout


def test_plugin_manifests_consistent():
    import json
    root = Path(__file__).resolve().parents[1]
    mk = json.loads((root / ".claude-plugin/marketplace.json").read_text())
    for p in mk["plugins"]:
        pj = json.loads((root / p["source"] / ".claude-plugin/plugin.json").read_text())
        assert pj["name"] == p["name"] and pj["version"] == p["version"]
    # core plugin must stay generic: no personal or domain-specific skills bundled
    assert [d.name for d in (root / "skills").iterdir()] == ["evolve"]


def test_doctor(iso):
    r = cli("doctor", "--cwd", str(iso["proj"]))
    assert r.returncode == 0, r.stdout
    assert "OK   hooks.json valid" in r.stdout and "FAIL" not in r.stdout


def test_version_in_sync():
    r = subprocess.run([sys.executable, str(CLI.parent / "bump.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_cli_stale_exit_code_and_warning(iso):
    t = iso["proj"] / "s.md"
    t.write_text("orig\n")
    pid = cli("propose", "--target", str(t), "--kind", "rule", "--scope", "project",
              "--reason", "x", stdin="new\n").stdout.split()[1]
    t.write_text("orig\nedit\n")
    assert "STALE" in cli("proposals").stdout
    r = cli("apply", pid)
    assert r.returncode == 3 and "stale" in r.stderr and "edit" in t.read_text()
    assert cli("apply", pid, "--force").returncode == 0
