import json
import os
import subprocess
import sys
from pathlib import Path

import evolve_core as core

CHANGELOG = """# Changelog
## [9.1.0] - x
### Added
- shiny new thing
## [9.0.0] - x
- big rework
## [2.0.0] - x
- old stuff
"""


def test_changelog_since():
    out = core.changelog_since(CHANGELOG, "2.3.0")
    assert "v9.1.0:" in out and "shiny new thing" in out and "big rework" in out
    assert "old stuff" not in out


def test_notice_and_dismiss(iso):
    assert core.update_notice() == ""
    core.save_json(core.update_file(), {"checked": core.now(), "latest": "9.1.0", "notes": "v9.1.0:\n  - shiny"})
    n = core.update_notice()
    assert "9.1.0" in n and "/plugin marketplace update evolve" in n and "shiny" in n
    info = core.load_json(core.update_file(), {})
    info["dismissed"] = "9.1.0"
    core.save_json(core.update_file(), info)
    assert core.update_notice() == ""
    core.save_json(core.update_file(), {"checked": core.now(), "latest": core.VERSION})
    assert core.update_notice() == ""  # same version = nothing


def test_check_due_and_optout(iso, monkeypatch):
    monkeypatch.delenv("SELF_EVOLVE_NO_UPDATE_CHECK")
    assert core.update_check_due()
    core.save_json(core.update_file(), {"checked": core.now()})
    assert not core.update_check_due()
    monkeypatch.setenv("SELF_EVOLVE_NO_UPDATE_CHECK", "1")
    core.save_json(core.update_file(), {"checked": 0})
    assert not core.update_check_due()


def test_offline_check_is_safe(iso, monkeypatch):
    monkeypatch.setattr(core, "UPDATE_URL", "http://127.0.0.1:9/nope")
    info = core.check_for_update(timeout=1)
    assert info["error"] and core.update_notice() == ""


def test_session_start_shows_update(iso):
    core.save_json(core.update_file(), {"checked": core.now(), "latest": "9.9.9"})
    hook = Path(__file__).resolve().parents[1] / "scripts" / "hook.py"
    out = subprocess.run([sys.executable, str(hook), "session-start"], input="{}", text=True,
                         capture_output=True, env=dict(os.environ)).stdout
    assert "9.9.9" in json.loads(out)["hookSpecificOutput"]["additionalContext"]
