"""The release workflow must only publish after the test workflow passed on main.

Dec 9 2026: v2.10.0, v2.11.0 and v2.11.1 were released while tests on main were
failing, because release.yml ran on every push that touched VERSION. These checks
stop that gate from being removed by accident. Plain text checks: stdlib only, no yaml.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
TEST = (ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")


def _trigger_block(text: str) -> str:
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip() in ("on:", '"on":', "'on':"))
    block = []
    for l in lines[start + 1:]:
        if l and not l.startswith((" ", "\t", "#")):
            break
        block.append(l)
    return "\n".join(block)


def test_release_runs_after_test_workflow_only():
    on = _trigger_block(RELEASE)
    assert "workflow_run:" in on
    assert "workflows: [test]" in on
    assert "branches: [main]" in on
    # a direct trigger would skip the tests again
    for direct in ("push:", "workflow_dispatch", "pull_request", "schedule:"):
        assert direct not in on, f"release.yml must not trigger on {direct}"


def test_release_needs_passing_push_run():
    assert "github.event.workflow_run.conclusion == 'success'" in RELEASE
    assert "github.event.workflow_run.event == 'push'" in RELEASE


def test_release_built_from_tested_commit():
    assert "ref: ${{ github.event.workflow_run.head_sha }}" in RELEASE
    assert '--target "$SHA"' in RELEASE


def test_gated_workflow_name_matches():
    assert "name: test" in TEST.splitlines()[0]


def test_release_refuses_stub_changelog():
    assert "(describe the update for users)" in RELEASE
    assert "(describe the update for users)" in (ROOT / "scripts" / "bump.py").read_text(encoding="utf-8")
