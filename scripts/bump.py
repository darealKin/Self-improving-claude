#!/usr/bin/env python3
"""Set ONE version everywhere.

  python3 scripts/bump.py 2.5.0        set version + add CHANGELOG stub
  python3 scripts/bump.py --check      exit 1 if anything is out of sync (CI uses this)

Source of truth: ./VERSION. Updates plugin.json (both), marketplace.json, the
"(vX.Y.Z)" tag at the end of every description, scripts/evolve_core.py VERSION,
the README badge, and (if `gh` works) the GitHub repo "About" description.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = [ROOT / ".claude-plugin/plugin.json",
             ROOT / "plugins/evolve-gamedev/.claude-plugin/plugin.json"]
MARKET = ROOT / ".claude-plugin/marketplace.json"
CORE = ROOT / "scripts/evolve_core.py"
README = ROOT / "README.md"
CHANGELOG = ROOT / "CHANGELOG.md"
REPO = "darealKin/Self-improving-claude"
ABOUT = "Claude Code plugin that makes Claude improve itself: learns from your corrections, you approve every change, undo anything."
TAG = re.compile(r"\s*\(v\d+\.\d+\.\d+\)$")


def tagged(desc: str, v: str) -> str:
    return TAG.sub("", desc) + f" (v{v})"


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def dump(p: Path, d: dict) -> None:
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def problems(v: str) -> list[str]:
    out = []
    for p in MANIFESTS:
        d = load(p)
        if d["version"] != v:
            out.append(f"{p.relative_to(ROOT)} version {d['version']}")
        if not d["description"].endswith(f"(v{v})"):
            out.append(f"{p.relative_to(ROOT)} description tag")
    m = load(MARKET)
    if m["metadata"]["version"] != v or not m["metadata"]["description"].endswith(f"(v{v})"):
        out.append("marketplace metadata")
    for pl in m["plugins"]:
        if pl["version"] != v or not pl["description"].endswith(f"(v{v})"):
            out.append(f"marketplace plugin {pl['name']}")
    if f'VERSION = "{v}"' not in CORE.read_text(encoding="utf-8"):
        out.append("evolve_core.VERSION")
    if f"version-{v}-" not in README.read_text(encoding="utf-8"):
        out.append("README badge")
    if f"## [{v}]" not in CHANGELOG.read_text(encoding="utf-8"):
        out.append("CHANGELOG section")
    return out


def set_version(v: str) -> None:
    (ROOT / "VERSION").write_text(v + "\n", encoding="utf-8")
    for p in MANIFESTS:
        d = load(p)
        d["version"], d["description"] = v, tagged(d["description"], v)
        dump(p, d)
    m = load(MARKET)
    m["metadata"].update(version=v, description=tagged(m["metadata"]["description"], v))
    for pl in m["plugins"]:
        pl.update(version=v, description=tagged(pl["description"], v))
    dump(MARKET, m)
    CORE.write_text(re.sub(r'VERSION = "[^"]+"', f'VERSION = "{v}"', CORE.read_text(encoding="utf-8"), count=1),
                    encoding="utf-8")
    r = README.read_text(encoding="utf-8")
    badge = f"![version](https://img.shields.io/badge/version-{v}-blue)"
    r = re.sub(r"!\[version\]\(https://img\.shields\.io/badge/version-[^)]+\)", badge, r) \
        if "![version]" in r else r.replace("\n", f"\n\n{badge}\n", 1)
    README.write_text(r, encoding="utf-8")
    c = CHANGELOG.read_text(encoding="utf-8")
    if f"## [{v}]" not in c:
        i = c.index("\n## [")
        c = c[:i] + f"\n## [{v}] - {date.today()}\n### Changed\n- (describe the update for users)\n" + c[i:]
        CHANGELOG.write_text(c, encoding="utf-8")
    try:  # GitHub "About" box
        subprocess.run(["gh", "api", "-X", "PATCH", f"repos/{REPO}", "-f",
                        f"description={ABOUT} (v{v})"], capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        pass


def main() -> int:
    if "--check" in sys.argv:
        v = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        bad = problems(v)
        print(f"version {v}: " + ("OK" if not bad else "OUT OF SYNC -> " + "; ".join(bad)))
        return 1 if bad else 0
    if len(sys.argv) != 2 or not re.fullmatch(r"\d+\.\d+\.\d+", sys.argv[1]):
        print(__doc__)
        return 1
    set_version(sys.argv[1])
    bad = problems(sys.argv[1])
    print("bumped to", sys.argv[1], "" if not bad else f"but: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
