"""Two Claude sessions writing at the same time must not lose data."""
import subprocess
import sys
import time
from pathlib import Path

import evolve_core as core

CLI = Path(__file__).resolve().parents[1] / "scripts" / "evolve.py"


def test_parallel_proposals_none_lost(iso):
    procs = [subprocess.Popen([sys.executable, str(CLI), "propose", "--target",
                               str(iso["proj"] / f"r{i}.md"), "--kind", "rule", "--scope",
                               "project", "--reason", f"p{i}"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True)
             for i in range(20)]
    for p in procs:
        p.communicate("# rule\n", timeout=30)
        assert p.returncode == 0
    props = core.list_proposals()
    assert len(props) == 20 and len({p["id"] for p in props}) == 20


def test_double_apply_only_once(iso):
    t = iso["proj"] / "x.md"
    p = core.add_proposal(str(t), "- a", "preference", "project", "r", mode="append")
    procs = [subprocess.Popen([sys.executable, str(CLI), "apply", p["id"]],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
             for _ in range(5)]
    codes = [pr.wait(timeout=30) for pr in procs]
    assert codes.count(0) == 1  # the others get "no pending proposal"
    assert t.read_text() == "- a\n"


def test_stale_lock_is_taken_over(iso):
    lock = Path(str(core.proposals_path()) + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text("dead")
    old = time.time() - 120
    import os
    os.utime(lock, (old, old))
    core.add_proposal(str(iso["proj"] / "y.md"), "x", "rule", "project", "r")
    assert not lock.exists() and len(core.list_proposals()) == 1


def test_lock_is_reentrant(iso):
    with core.locked(core.proposals_path()):
        with core.locked(core.proposals_path()):
            pass
    assert not Path(str(core.proposals_path()) + ".lock").exists()
