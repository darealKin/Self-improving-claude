from pathlib import Path

import evolve_core as core
import pytest


def _proj(tmp_path, name, rule):
    p = tmp_path / name
    (p / ".claude/rules").mkdir(parents=True)
    (p / ".claude/rules/team.md").write_text(rule)
    core.project_home(str(p))  # create store
    return p


def test_publish_writes_member_folder(iso, tmp_path):
    p = _proj(tmp_path, "a", "- use UpdateAsync\n")
    r = core.team_publish(str(tmp_path / "team"), str(p), "Kin Dev!")
    dest = tmp_path / "team/members/kin-dev"
    assert r["published"] >= 1 and (dest / "manifest.json").is_file()
    assert (dest / "project/rules/team.md").read_text() == "- use UpdateAsync\n"
    assert not list(dest.rglob("global*"))  # never shares personal globals


def test_publish_refuses_secrets(iso, tmp_path):
    p = _proj(tmp_path, "a", "token ghp_" + "a" * 36 + "\n")
    with pytest.raises(core.SecretFound):
        core.team_publish(str(tmp_path / "team"), str(p), "me")
    assert not (tmp_path / "team/members/me").exists()


def test_pull_skips_self_and_queues_others(iso, tmp_path):
    team = str(tmp_path / "team")
    core.team_publish(team, str(_proj(tmp_path, "a", "- mine\n")), "me")
    core.team_publish(team, str(_proj(tmp_path, "b", "- theirs\n")), "bob")
    r = core.team_pull(team, str(tmp_path / "a"), "me")
    assert r["members"] == ["bob"] and r["queued"]


def test_bad_member_name():
    with pytest.raises(ValueError):
        core._member_slug("!!!")


def test_pull_empty_team(iso, tmp_path):
    assert core.team_pull(str(tmp_path / "none"), None, "me")["queued"] == []
