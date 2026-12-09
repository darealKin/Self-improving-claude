import json

import evolve_core as core


def test_backfill_imports_once(iso, tmp_path, monkeypatch):
    root = tmp_path / "projects" / "p1"
    root.mkdir(parents=True)
    cwd = str(iso["proj"])
    recs = [
        {"type": "user", "sessionId": "s", "uuid": "1", "cwd": cwd,
         "message": {"role": "user", "content": "no thats wrong, I told you UpdateAsync"}},
        {"type": "user", "sessionId": "s", "uuid": "2", "cwd": cwd,
         "message": {"role": "user", "content": "make a shop"}},
        {"type": "user", "sessionId": "s", "uuid": "3", "cwd": cwd,
         "message": {"role": "user", "content": [
             {"type": "tool_result", "is_error": True, "content": "rojo: not found"}]}},
        {"type": "assistant", "sessionId": "s", "uuid": "4", "message": {"content": "no wrong!!"}},
    ]
    (root / "a.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\nnot json\n")
    monkeypatch.setenv("SELF_EVOLVE_TRANSCRIPTS", str(tmp_path / "projects"))
    r = core.backfill()
    assert r == {"correction": 1, "tool_error": 1, "files": 1}
    assert core.backfill()["correction"] == 0  # idempotent
    kinds = [e["kind"] for e in core.pending_events(cwd)]
    assert sorted(kinds) == ["correction", "tool_error"]
