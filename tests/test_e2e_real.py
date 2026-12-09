"""Real Claude Code end-to-end run (opt-in: SELF_EVOLVE_E2E=1, needs a logged-in `claude`)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (os.environ.get("SELF_EVOLVE_E2E") and shutil.which("claude")),
                                reason="set SELF_EVOLVE_E2E=1 with a logged-in claude CLI")


def test_real_failed_command_is_captured(iso):
    subprocess.run(["git", "init", "-q"], cwd=iso["proj"])
    env = dict(os.environ, SELF_EVOLVE_HOME=str(iso["home"]), SELF_EVOLVE_NO_UPDATE_CHECK="1")
    subprocess.run(["claude", "-p", "Run the shell command: ls /definitely/not/here",
                    "--plugin-dir", str(ROOT), "--allowedTools", "Bash"],
                   cwd=iso["proj"], env=env, capture_output=True, text=True, timeout=300)
    events = [json.loads(l) for l in
              (iso["proj"] / ".claude/self-evolve/events.jsonl").read_text().splitlines()]
    kinds = [e["kind"] for e in events]
    assert "tool_error" in kinds and "session_end" in kinds
    err = next(e for e in events if e["kind"] == "tool_error")
    assert err["tool"] == "Bash" and "Exit code" in err["error"]
