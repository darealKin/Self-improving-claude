import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


@pytest.fixture(autouse=True)
def iso(tmp_path, monkeypatch):
    """Isolate global store + project dir per test."""
    home = tmp_path / "ghome"
    proj = tmp_path / "proj"
    proj.mkdir()
    monkeypatch.setenv("SELF_EVOLVE_HOME", str(home))
    monkeypatch.delenv("SELF_EVOLVE_DISABLE", raising=False)
    monkeypatch.setenv("SELF_EVOLVE_NO_UPDATE_CHECK", "1")  # tests never hit the network
    return {"home": home, "proj": proj}
