import json
import subprocess
import sys
from pathlib import Path

import evolve_core as core

HOOK = Path(__file__).resolve().parents[1] / "scripts/hook.py"


def _hook(event, payload):
    r = subprocess.run([sys.executable, str(HOOK), event], input=json.dumps(payload),
                       capture_output=True, text=True)
    return json.loads(r.stdout) if r.stdout.strip() else {}


def _learn(text):
    core.global_home().mkdir(parents=True, exist_ok=True)
    f = core.global_home() / "learnings.md"
    f.write_text(text)
    return f


def test_ids_assigned_stable_and_continue(iso):
    f = _learn("# notes\n- use task.wait\n- short answers\n  - nested stays\n")
    core.ensure_lesson_ids(f, "global")
    t = f.read_text()
    assert "- [G1] use task.wait" in t and "- [G2] short answers" in t and "  - nested stays" in t
    f.write_text(t + "- new one\n")
    core.ensure_lesson_ids(f, "global")
    assert "- [G3] new one" in f.read_text() and f.read_text().count("[G1]") == 1


def test_session_start_shows_ids_and_cite_hint(iso):
    _learn("- use task.wait\n")
    ctx = _hook("session-start", {"cwd": str(iso["proj"])})["hookSpecificOutput"]["additionalContext"]
    assert "[G1] use task.wait" in ctx and "cite" in ctx


def test_stop_logs_citations_once_per_session(iso):
    _learn("- [G1] use task.wait\n- [G2] short answers\n")
    for _ in range(2):
        _hook("stop", {"cwd": str(iso["proj"]), "session_id": "s1",
                       "last_assistant_message": "Using task.wait (G1) here."})
    u = {x["id"]: x["cites"] for x in core.lesson_usage(str(iso["proj"]))}
    assert u == {"G1": 1, "G2": 0}


def test_stop_reads_transcript_tail(iso, tmp_path):
    _learn("- [G1] use task.wait\n")
    tp = tmp_path / "t.jsonl"
    tp.write_text("\n" + json.dumps({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "per (G1)"}]}}) + "\n")
    _hook("stop", {"cwd": str(iso["proj"]), "session_id": "s", "transcript_path": str(tp)})
    assert core.lesson_usage(str(iso["proj"]))[0]["cites"] == 1


def test_similar_lessons(iso):
    _learn("- [G1] use task.wait instead of wait in luau scripts\n"
           "- [G2] in luau scripts use task.wait instead of wait()\n- [G3] keep answers short\n")
    sim = core.similar_lessons(str(iso["proj"]))
    assert [(s["a"], s["b"]) for s in sim] == [("G1", "G2")]


def test_correction_matching_lesson_counts_as_repeat(iso):
    _learn("- [G1] use task.wait instead of wait in luau\n- [G2] keep answers short\n")
    _hook("prompt", {"cwd": str(iso["proj"]), "session_id": "s",
                     "prompt": "no, I told you use task.wait not wait"})
    _hook("prompt", {"cwd": str(iso["proj"]), "session_id": "s",
                     "prompt": "no that's wrong, the button is red"})
    u = {x["id"]: x["repeats"] for x in core.lesson_usage(str(iso["proj"]))}
    assert u == {"G1": 1, "G2": 0}


def test_non_correction_never_counts(iso):
    _learn("- [G1] use task.wait instead of wait in luau\n")
    _hook("prompt", {"cwd": str(iso["proj"]), "prompt": "can you use task.wait instead of wait here"})
    assert core.lesson_usage(str(iso["proj"]))[0]["repeats"] == 0


def test_session_start_flags_repeated_lessons(iso):
    _learn("- [G1] use task.wait instead of wait in luau\n")
    for _ in range(2):
        core.log_repeats("no use task.wait not wait luau", str(iso["proj"]), "s")
    ctx = _hook("session-start", {"cwd": str(iso["proj"])})["hookSpecificOutput"]["additionalContext"]
    assert "broke them before): G1" in ctx
