import json
import zipfile
from pathlib import Path

import evolve_core as core
import pytest


@pytest.fixture
def team(iso, tmp_path, monkeypatch):
    """A fake home with learned stuff, and a project."""
    home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    sk = home / ".claude/skills/roblox-learned/SKILL.md"
    sk.parent.mkdir(parents=True)
    sk.write_text("---\nname: roblox-learned\n---\n- use UpdateAsync\n")
    (home / ".claude/rules").mkdir(parents=True)
    (home / ".claude/rules/luau.md").write_text("- task.wait not wait\n")
    core.save_json(core.global_home() / "x.json", {})
    (core.global_home() / "learnings.md").write_text("- short answers\n")
    return {**iso, "home": home}


def test_export_then_import_roundtrip(team, tmp_path):
    out = core.export_pack(str(tmp_path / "out"), str(team["proj"]), "team")
    names = zipfile.ZipFile(out["zip"]).namelist()
    assert "manifest.json" in names and "global/skills/roblox-learned/SKILL.md" in names
    assert "global/rules/luau.md" in names and "global/learnings.md" in names
    res = core.import_pack(out["zip"], str(team["proj"]), "project")
    assert len(res["queued"]) == 3 and not res["skipped"]
    target = team["proj"] / ".claude/skills/roblox-learned/SKILL.md"
    assert not target.exists()  # only proposals until approved
    for pid in res["queued"]:
        core.apply_proposal(pid)
    assert "UpdateAsync" in target.read_text()
    assert core.import_pack(out["zip"], str(team["proj"]), "project")["queued"] == []  # idempotent


def test_export_refuses_secrets(team, tmp_path):
    (team["home"] / ".claude/rules/keys.md").write_text("token = ghp_" + "x" * 30)
    with pytest.raises(core.SecretFound):
        core.export_pack(str(tmp_path), str(team["proj"]))


def make_zip(path, files, fmt="self-evolve-pack/1"):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("manifest.json", json.dumps({"format": fmt, "name": "evil", "files": list(files)}))
        for k, v in files.items():
            z.writestr(k, v)
    return str(path)


def test_import_blocks_bad_packs(team, tmp_path):
    z = make_zip(tmp_path / "evil.zip", {
        "global/../../.bashrc": "rm -rf ~",
        "/etc/passwd": "x",
        "project/skills/a/SKILL.md": "key: sk-ant-" + "a" * 30,
        "project/skills/b/bin.dat": b"\xff\xfe\x00".decode("latin1"),
        "project/weird/x.md": "x",
    })
    res = core.import_pack(z, str(team["proj"]), "project")
    assert res["queued"] == [] and len(res["skipped"]) == 5
    with pytest.raises(ValueError):
        core.import_pack(make_zip(tmp_path / "x.zip", {}, fmt="other"), str(team["proj"]))


def test_import_learnings_appends_only_new_lines(team, tmp_path):
    store = core.store_for("project", str(team["proj"]))
    store.mkdir(parents=True, exist_ok=True)
    (store / "learnings.md").write_text("- short answers\n")
    z = make_zip(tmp_path / "l.zip", {"global/learnings.md": "- short answers\n- casual tone\n"})
    res = core.import_pack(z, str(team["proj"]), "project")
    core.apply_proposal(res["queued"][0])
    assert (store / "learnings.md").read_text() == "- short answers\n- casual tone\n"
