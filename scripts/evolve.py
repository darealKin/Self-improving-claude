#!/usr/bin/env python3
"""self-evolve CLI used by the /evolve:* commands.

  evolve.py pending [--cwd D]            friction events since last learn (JSON)
  evolve.py mark-learned [--cwd D]
  evolve.py propose --target P --kind K --scope S --reason R [--mode write|append] < content
  evolve.py proposals [--all]            list proposals with diffs
  evolve.py apply ID                     ONLY after the user said yes
  evolve.py reject ID [--why TEXT]
  evolve.py snapshots | undo [ID]
  evolve.py snapshot PATH...             manual snapshot
  evolve.py skills [--stale-days N]      scored skill list
  evolve.py skill-use PATH [--helped]
  evolve.py skill-state PATH STATE
  evolve.py critic --score N --task T [--lesson L] [--cwd D] < json details
  evolve.py stats [--days N] [--cwd D]
  evolve.py paths [--cwd D]              where everything lives
  evolve.py insights [--days N] [--cwd D] signals for "what to improve next"
  evolve.py doctor [--cwd D]             health checks (exit 1 if any fail)
  evolve.py report [--sent]             preview crash report for the creator (--sent: mark done)
  evolve.py update [--check] [--dismiss] show/check plugin updates
  evolve.py export [--dest D] [--name N] [--project-only]   learned stuff -> zip pack
  evolve.py import ZIP [--scope project|global]           pack -> proposals
  evolve.py label TS=true|false ...     record whether a captured correction was real (flywheel)
  evolve.py team publish|pull --dir D --member NAME   share project learnings via a team folder/repo
  evolve.py backfill [--days N] [--here] import corrections/errors from past chats
"""
from __future__ import annotations

import argparse
import json
import os
import sys
for _s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252: never crash on ⚠/emoji
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evolve_core as core  # noqa: E402


def j(x) -> None:
    print(json.dumps(x, indent=2, ensure_ascii=False))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="evolve")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("pending", "mark-learned", "stats", "paths"):
        s = sub.add_parser(name)
        s.add_argument("--cwd", default=os.getcwd())
        if name == "stats":
            s.add_argument("--days", type=int, default=7)
    s = sub.add_parser("propose")
    for a in ("--target", "--kind", "--scope", "--reason"):
        s.add_argument(a, required=True)
    s.add_argument("--mode", default="write")
    s = sub.add_parser("proposals")
    s.add_argument("--all", action="store_true")
    s = sub.add_parser("apply")
    s.add_argument("id")
    s.add_argument("--force", action="store_true", help="apply even if the file changed since proposing")
    s = sub.add_parser("reject")
    s.add_argument("id")
    s.add_argument("--why", default="")
    sub.add_parser("snapshots")
    sub.add_parser("undo").add_argument("id", nargs="?")
    sub.add_parser("snapshot").add_argument("paths", nargs="+")
    sub.add_parser("skills").add_argument("--stale-days", type=int, default=30)
    s = sub.add_parser("skill-use")
    s.add_argument("path")
    s.add_argument("--helped", action="store_true")
    s = sub.add_parser("skill-state")
    s.add_argument("path")
    s.add_argument("state", choices=["active", "stale", "archived"])
    s = sub.add_parser("critic")
    s.add_argument("--score", type=float, required=True)
    s.add_argument("--task", required=True)
    s.add_argument("--lesson", default="")
    s.add_argument("--cwd", default=os.getcwd())

    s = sub.add_parser("insights")
    s.add_argument("--days", type=int, default=14)
    s.add_argument("--cwd", default=os.getcwd())
    sub.add_parser("doctor").add_argument("--cwd", default=os.getcwd())
    sub.add_parser("report").add_argument("--sent", action="store_true")
    s = sub.add_parser("update")
    s.add_argument("--check", action="store_true")
    s.add_argument("--dismiss", action="store_true")
    s = sub.add_parser("export")
    s.add_argument("--dest", default=".")
    s.add_argument("--name", default="evolve-pack")
    s.add_argument("--project-only", action="store_true")
    s.add_argument("--cwd", default=os.getcwd())
    s = sub.add_parser("import")
    s.add_argument("zip")
    s.add_argument("--scope", choices=["project", "global"], default="project")
    s.add_argument("--cwd", default=os.getcwd())
    s = sub.add_parser("label")
    s.add_argument("pairs", nargs="+", help="EVENT_TS=true|false")
    s.add_argument("--cwd", default=os.getcwd())
    s = sub.add_parser("team")
    s.add_argument("action", choices=["publish", "pull"])
    s.add_argument("--dir", required=True)
    s.add_argument("--member", required=True)
    s.add_argument("--cwd", default=os.getcwd())
    s = sub.add_parser("lessons")
    s.add_argument("--cwd", default=os.getcwd())
    s = sub.add_parser("auto")
    s.add_argument("state", nargs="?", choices=["on", "off", "status"], default="status")
    s = sub.add_parser("backfill")
    s.add_argument("--days", type=int, default=30)
    s.add_argument("--here", action="store_true", help="only this project")
    s.add_argument("--cwd", default=os.getcwd())

    a = ap.parse_args(argv)
    try:
        if a.cmd == "pending":
            j(core.pending_events(a.cwd))
        elif a.cmd == "mark-learned":
            core.mark_learned(a.cwd)
            print("ok")
        elif a.cmd == "propose":
            p = core.add_proposal(a.target, sys.stdin.read(), a.kind, a.scope, a.reason, a.mode)
            print(f"proposal {p['id']} -> {p['target']}")
        elif a.cmd == "proposals":
            for p in core.list_proposals(None if a.all else "pending"):
                warn = ("\n⚠ STALE: this file was edited after the proposal was made; the diff below "
                        "is against the CURRENT file and applying overwrites those edits."
                        if p["status"] == "pending" and core.is_stale(p) else "")
                print(f"## [{p['id']}] {p['kind']} ({p['scope']}) {p['status']}{warn}\n"
                      f"target: {p['target']}\nwhy: {p['reason']}\n```diff\n"
                      f"{core.proposal_diff(p) if p['status'] == 'pending' else '(done)'}```\n")
        elif a.cmd == "apply":
            p = core.apply_proposal(a.id, force=a.force)
            print(f"applied {p['id']} -> {p['target']} (undo: snapshot {p['snapshot']})")
        elif a.cmd == "reject":
            core.reject_proposal(a.id, a.why)
            print(f"rejected {a.id}")
        elif a.cmd == "snapshots":
            for m in core.list_snapshots()[-20:]:
                print(f"{m['id']}  {m.get('label', '')}  ({len(m['files'])} files)")
        elif a.cmd == "undo":
            j(core.undo(a.id))
        elif a.cmd == "snapshot":
            print(core.snapshot(a.paths, label="manual"))
        elif a.cmd == "skills":
            j(core.skill_scores(a.stale_days))
        elif a.cmd == "skill-use":
            core.record_skill_use(a.path, a.helped)
            print("ok")
        elif a.cmd == "skill-state":
            core.set_skill_state(a.path, a.state)
            print("ok")
        elif a.cmd == "critic":
            details = sys.stdin.read() if not sys.stdin.isatty() else ""
            core.append_jsonl(core.global_home() / "critic.jsonl",
                              {"ts": core.now(), "score": a.score, "task": a.task,
                               "lesson": a.lesson, "cwd": a.cwd, "details": details[:4000],
                               "domain": core.detect_domain(a.task + details)})
            print("logged")
        elif a.cmd == "stats":
            j(core.stats(a.cwd, a.days))
        elif a.cmd == "insights":
            j(core.insights(a.cwd, a.days))
        elif a.cmd == "doctor":
            res = core.doctor(a.cwd)
            for r in res:
                print(f"{'OK  ' if r['ok'] else 'FAIL'} {r['check']}: {r['detail']}")
            return 0 if all(r["ok"] for r in res) else 1
        elif a.cmd == "report":
            if a.sent:
                core.mark_reported()
                print("marked as reported")
            else:
                j(core.build_report())
        elif a.cmd == "update":
            info = core.check_for_update() if a.check else core.load_json(core.update_file(), {})
            if a.dismiss and info.get("latest"):
                info["dismissed"] = info["latest"]
                core.save_json(core.update_file(), info)
            j({"installed": core.VERSION, **info, "notice": core.update_notice()})
        elif a.cmd == "export":
            j(core.export_pack(a.dest, a.cwd, a.name, include_global=not a.project_only))
        elif a.cmd == "import":
            j(core.import_pack(a.zip, a.cwd, a.scope))
        elif a.cmd == "label":
            v = {}
            for pair in a.pairs:
                ts, _, val = pair.partition("=")
                if val.lower() not in ("true", "false"):
                    raise ValueError(f"bad label {pair!r}, use TS=true or TS=false")
                v[ts] = val.lower() == "true"
            print(f"labeled {core.label_events(a.cwd, v)} new; accuracy: {core.personal_accuracy()}")
        elif a.cmd == "team":
            fn = core.team_publish if a.action == "publish" else core.team_pull
            j(fn(a.dir, a.cwd, a.member))
        elif a.cmd == "lessons":
            j({"usage": core.lesson_usage(a.cwd), "similar": core.similar_lessons(a.cwd)})
        elif a.cmd == "auto":
            if a.state != "status":
                core.set_setting("auto", a.state == "on")
            print("auto mode: " + ("ON" if core.get_settings()["auto"] else "OFF"))
        elif a.cmd == "backfill":
            j(core.backfill(a.days, a.cwd if a.here else None))
        elif a.cmd == "paths":
            j({"global": str(core.global_home()),
               "project": str(core.project_home(a.cwd)) if core.project_home(a.cwd) else None,
               "global_rules": "~/.claude/rules/", "project_rules": f"{a.cwd}/.claude/rules/",
               "global_skills": "~/.claude/skills/", "project_skills": f"{a.cwd}/.claude/skills/",
               "domain_packs": "~/.claude/skills/<domain>-learned/SKILL.md"})
    except core.StaleProposal as e:
        print(f"stale: {e}", file=sys.stderr)
        return 3
    except (KeyError, LookupError, ValueError, TimeoutError, core.SecretFound) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # unexpected = plugin bug: log it for /evolve:report
        core.record_plugin_error(f"cli:{a.cmd}", e)
        print(f"self-evolve internal error ({type(e).__name__}). Logged; run /evolve:report to send it to the creator.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
