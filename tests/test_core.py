import json

import evolve_core as core
import pytest


@pytest.mark.parametrize("text", [
    "no that's wrong",
    "I told you to use UpdateAsync",
    "bro it still doesn't work AGAIN!!",
    "from now on always add the script header",
    "undo that, you broke the datastore",
])
def test_detects_corrections(text):
    assert core.detect_friction(text) is not None


@pytest.mark.parametrize("text", [
    "can you make a shop UI",
    "add a JSON API for the leaderboard",
    "thanks looks good",
    "",
])
def test_ignores_normal(text):
    assert core.detect_friction(text) is None


def test_domain_tag(monkeypatch):
    assert core.detect_friction("no wrong, the DataStore must use UpdateAsync")["domain"] == "roblox"
    assert core.detect_friction("no wrong, run pytest first")["domain"] == "python"
    assert core.detect_friction("no that's wrong")["domain"] is None


def test_custom_domain(monkeypatch):
    monkeypatch.setenv("SELF_EVOLVE_DOMAINS", json.dumps({"blender": r"\bbpy\b"}))
    import importlib
    m = importlib.reload(core)
    assert m.detect_domain("bpy export broke") == "blender"
    monkeypatch.delenv("SELF_EVOLVE_DOMAINS")
    importlib.reload(core)


def test_fingerprint_ignores_numbers_paths():
    a = core.fingerprint("Error at /home/a/x.lua:12 code 5")
    b = core.fingerprint("Error at /tmp/b/y.lua:99 code 7")
    assert a == b
    assert a != core.fingerprint("totally different")


def test_events_and_mark_learned(iso):
    cwd = str(iso["proj"])
    core.log_event(cwd, "correction", text="x")
    assert len(core.pending_events(cwd)) == 1
    assert (iso["proj"] / ".claude/self-evolve/events.jsonl").exists()
    core.mark_learned(cwd)
    assert core.pending_events(cwd) == []


def test_proposal_requires_apply_then_undo(iso):
    target = iso["proj"] / ".claude/rules/ds.md"
    p = core.add_proposal(str(target), "# DS\n- use UpdateAsync\n", "rule", "project", "seen 2x")
    assert not target.exists()  # nothing written before approval
    assert "+- use UpdateAsync" in core.proposal_diff(p)
    core.apply_proposal(p["id"])
    assert target.read_text().startswith("# DS")
    r = core.undo()
    assert not target.exists()  # file did not exist before -> removed
    core.undo(r["redo_snapshot"])  # undo is itself undoable
    assert target.exists()


def test_append_mode_and_reject(iso):
    f = iso["proj"] / "learnings.md"
    f.write_text("- one\n")
    p = core.add_proposal(str(f), "- two", "preference", "project", "r", mode="append")
    core.apply_proposal(p["id"])
    assert f.read_text() == "- one\n- two\n"
    core.undo()
    assert f.read_text() == "- one\n"
    p2 = core.add_proposal(str(f), "- three", "preference", "project", "r", mode="append")
    core.reject_proposal(p2["id"], "nah")
    assert core.list_proposals() == []
    with pytest.raises(KeyError):
        core.apply_proposal(p2["id"])


def test_bad_kind():
    with pytest.raises(ValueError):
        core.add_proposal("/tmp/x", "c", "virus", "global", "r")


def test_snapshot_prune_keeps_limit(iso, monkeypatch):
    monkeypatch.setattr(core, "MAX_SNAPSHOTS", 3)
    f = iso["proj"] / "a.txt"
    f.write_text("x")
    for _ in range(6):
        core.snapshot([str(f)])
    assert len(core.list_snapshots()) == 3


def test_skill_scores(iso):
    s = iso["proj"] / ".claude/skills/a/SKILL.md"
    s.parent.mkdir(parents=True)
    s.write_text("x")
    core.register_skill(s)
    for _ in range(4):
        core.record_skill_use(str(s), helped=True)
    sc = core.skill_scores()[0]
    assert sc["uses"] == 4 and sc["helped"] == 4 and sc["score"] > 70 and not sc["stale"]


def test_stats(iso):
    cwd = str(iso["proj"])
    core.log_event(cwd, "correction", domain="web")
    core.log_event(cwd, "tool_error", fingerprint="f")
    core.log_event(cwd, "repeated_error", fingerprint="f")
    st = core.stats(cwd)
    assert st["events"]["correction"] == 1 and st["domains"] == {"web": 1}
    assert st["repeated_errors"] == 1
    json.dumps(st)


def test_insights(iso):
    cwd = str(iso["proj"])
    for _ in range(3):
        core.log_event(cwd, "tool_error", fingerprint="abc", error="DataStore 502", domain="roblox")
    core.log_event(cwd, "correction", categories=["negation", "repetition"])
    core.append_jsonl(core.global_home() / "critic.jsonl",
                      {"ts": core.now(), "score": 6, "task": "t", "lesson": "pcall it",
                       "details": json.dumps({"scores": {"safety": 3, "quality": 8}})})
    ins = core.insights(cwd)
    assert ins["still_failing"][0]["count"] == 3 and ins["still_failing"][0]["after_last_apply"]
    assert ins["critic_weakest"][0]["dimension"] == "safety"
    assert ins["correction_categories"]["negation"] == 1
    assert ins["domains"] == {"roblox": 3}
    json.dumps(ins)


def test_logs_are_gitignored(iso):
    core.log_event(str(iso["proj"]), "correction", text="secret-ish prompt")
    gi = (iso["proj"] / ".claude/self-evolve/.gitignore").read_text()
    assert "events.jsonl" in gi and "state.json" in gi


def test_migrates_old_folder(iso):
    old = iso["proj"] / ".claude/kin-evolve"
    old.mkdir(parents=True)
    (old / "learnings.md").write_text("- keep me")
    new = core.project_home(str(iso["proj"]))
    assert new.name == "self-evolve" and (new / "learnings.md").read_text() == "- keep me"


def test_insights_lists_forgotten(iso):
    f = iso["proj"] / "learnings.md"
    f.write_text("- use tabs\n- short answers\n")
    p = core.add_proposal(str(f), "- short answers\n", "preference", "project", "forget: use tabs")
    core.apply_proposal(p["id"])
    assert core.insights(str(iso["proj"]))["forgotten"] == ["use tabs"]


def test_stale_write_proposal_refused(iso):
    f = iso["proj"] / "rule.md"
    f.write_text("- old\n")
    p = core.add_proposal(str(f), "- new\n", "rule", "project", "r")
    f.write_text("- old\n- my manual edit\n")  # user edits after proposal
    assert core.is_stale(core.list_proposals()[0])
    with pytest.raises(core.StaleProposal):
        core.apply_proposal(p["id"])
    assert "my manual edit" in f.read_text()  # untouched
    core.apply_proposal(p["id"], force=True)  # explicit re-approval
    assert f.read_text() == "- new\n"
    core.undo()
    assert "my manual edit" in f.read_text()  # and still recoverable


def test_append_not_stale_and_new_file_ok(iso):
    f = iso["proj"] / "learn.md"
    f.write_text("- a\n")
    p = core.add_proposal(str(f), "- b", "preference", "project", "r", mode="append")
    f.write_text("- a\n- edited\n")
    core.apply_proposal(p["id"])  # append keeps edits, so allowed
    assert f.read_text() == "- a\n- edited\n- b\n"
    g = iso["proj"] / "new.md"
    p2 = core.add_proposal(str(g), "x", "rule", "project", "r")
    core.apply_proposal(p2["id"])
    assert g.exists()


def test_label_flywheel(iso):
    cwd = str(iso["proj"])
    a = core.log_event(cwd, "correction", text="no thats wrong")
    b = core.log_event(cwd, "correction", text="no worries lol")
    assert core.personal_accuracy() is None
    assert core.label_events(cwd, {str(a["ts"]): True, str(b["ts"]): False}) == 2
    assert core.label_events(cwd, {str(a["ts"]): True}) == 0  # no duplicates
    acc = core.personal_accuracy()
    assert acc == {"labeled": 2, "real": 1, "false_alarms": 1, "precision": 0.5}
    assert core.insights(cwd)["detector_on_your_messages"]["precision"] == 0.5


def test_events_in_same_clock_tick_get_distinct_ts(iso, monkeypatch):
    # Windows' clock can return the same time.time() twice in a row
    monkeypatch.setattr(core, "now", lambda: 1_800_000_000.5)
    cwd = str(iso["proj"])
    a = core.log_event(cwd, "correction", text="no thats wrong")
    b = core.log_event(cwd, "correction", text="no worries lol")
    assert str(a["ts"]) != str(b["ts"])
    assert core.label_events(cwd, {str(a["ts"]): True, str(b["ts"]): False}) == 2


def test_scrub_secrets_and_email(iso):
    t = "my key sk-ant-" + "a" * 30 + " mail me@x.com password: hunter2hunter ok"
    out = core.scrub(t)
    assert "sk-ant" not in out and "me@x.com" not in out and "hunter2" not in out
    assert out.endswith("ok")
    rec = core.log_event(str(iso["proj"]), "correction", text=t)
    assert "<secret>" in rec["text"] and "<email>" in rec["text"]
    assert core.scrub("no, use task.wait") == "no, use task.wait"
