import json
import os
import subprocess
import sys
from pathlib import Path

import evolve_core as core

HOOK = Path(__file__).resolve().parents[1] / "scripts" / "hook.py"


def hook(event, payload):
    return subprocess.run([sys.executable, str(HOOK), event], input=json.dumps(payload),
                          text=True, capture_output=True, env=dict(os.environ))


def make_skill(iso, name="ds-safety"):
    f = iso["proj"] / ".claude" / "skills" / name / "SKILL.md"
    f.parent.mkdir(parents=True)
    f.write_text(f"---\nname: {name}\n---\n")
    return f


def reg(f):
    return core.load_json(core.skills_registry(), {})[str(f.resolve())]


def test_find_skill(iso):
    f = make_skill(iso)
    assert core.find_skill("ds-safety", str(iso["proj"])) == f
    assert core.find_skill("evolve-gamedev:ds-safety", str(iso["proj"])) == f
    assert core.find_skill("../../etc", str(iso["proj"])) is None


def test_skill_tool_then_clean_session_counts_helped(iso):
    f = make_skill(iso)
    base = {"cwd": str(iso["proj"]), "session_id": "s1"}
    hook("skill-used", {**base, "tool_name": "Skill", "tool_input": {"skill": "ds-safety"}})
    assert reg(f)["uses"] == 1
    hook("session-end", {**base, "reason": "other"})
    r = reg(f)
    assert r["helped"] == 1 and r.get("hurt", 0) == 0


def test_correction_after_skill_counts_hurt(iso):
    f = make_skill(iso)
    base = {"cwd": str(iso["proj"]), "session_id": "s2"}
    hook("skill-used", {**base, "tool_name": "Read", "tool_input": {"file_path": str(f)}})
    hook("prompt", {**base, "prompt": "no thats wrong, I told you to use UpdateAsync"})
    hook("session-end", {**base, "reason": "other"})
    r = reg(f)
    assert r["hurt"] == 1 and r["helped"] == 0  # settled once, not double counted


def test_other_session_not_blamed(iso):
    f = make_skill(iso)
    hook("skill-used", {"cwd": str(iso["proj"]), "session_id": "a", "tool_name": "Skill",
                        "tool_input": {"skill": "ds-safety"}})
    hook("prompt", {"cwd": str(iso["proj"]), "session_id": "b", "prompt": "no wrong!!"})
    assert reg(f).get("hurt", 0) == 0


def test_non_skill_reads_ignored(iso):
    other = iso["proj"] / "README.md"
    other.write_text("x")
    hook("skill-used", {"cwd": str(iso["proj"]), "tool_name": "Read",
                        "tool_input": {"file_path": str(other)}})
    assert core.load_json(core.skills_registry(), {}) == {}


def test_scores_prefer_helpful_skill(iso):
    good, bad = make_skill(iso, "good"), make_skill(iso, "bad")
    for f, outcome in ((good, "helped"), (bad, "hurt")):
        for i in range(4):
            core.log_skill_use(f, f"s-{f.parent.name}-{i}", "Skill")
            core.attribute_skill_uses(f"s-{f.parent.name}-{i}", outcome)
    scores = {Path(s["path"]).parent.name: s["score"] for s in core.skill_scores()}
    assert scores["good"] > 70 > 30 > scores["bad"]
