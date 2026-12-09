#!/usr/bin/env python3
"""self-evolve hook entry. Usage: hook.py <event>  (reads hook JSON on stdin).

Rules: never block the session, never crash (exit 0 always), no network,
no LLM calls. Target < 100 ms. Set SELF_EVOLVE_DEBUG=1 to see errors on stderr.
"""
from __future__ import annotations

import json
import os
import sys
for _s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252: never crash on ⚠/emoji
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evolve_core as core  # noqa: E402

MANAGED_MARKERS = ("/.claude/rules/", "/.claude/skills/", "/CLAUDE.md")


def _out(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj))


def on_prompt(d: dict) -> None:
    prompt = d.get("prompt") or ""
    if prompt.lstrip().startswith("/"):  # slash commands are not corrections
        return
    hit = core.detect_friction(prompt)
    if hit:
        core.log_event(d.get("cwd"), "correction", session=d.get("session_id"),
                       text=prompt[:1000], **hit)
        core.attribute_skill_uses(d.get("session_id"), "hurt")
        core.log_repeats(prompt[:1000], d.get("cwd"), d.get("session_id"))


def _err_text(d: dict) -> str:
    if d.get("error"):
        return str(d["error"])
    r = d.get("tool_response")
    if isinstance(r, dict):
        if r.get("is_error"):
            return str(r.get("stderr") or r.get("error") or r)
        code = r.get("exit_code", r.get("exitCode"))
        if isinstance(code, int) and code != 0:
            return str(r.get("stderr") or r.get("stdout") or "")[-800:]
    return ""


def on_tool_failure(d: dict) -> None:
    if d.get("is_interrupt"):  # the user stopped Claude mid-action: strong friction signal
        tin = d.get("tool_input") or {}
        core.log_event(d.get("cwd"), "interrupt", session=d.get("session_id"), tool=d.get("tool_name"),
                       command=str(tin.get("command") or tin.get("file_path") or "")[:300])
        core.attribute_skill_uses(d.get("session_id"), "hurt")
        return
    err = _err_text(d)
    if not err:
        return
    tin = d.get("tool_input") or {}
    cmd = tin.get("command") or tin.get("file_path") or ""
    fp = core.fingerprint(f"{d.get('tool_name')}:{err}")
    cwd = d.get("cwd")
    # repeated = same fingerprint already seen in this project
    seen = sum(1 for e in core.read_jsonl(core.events_path(cwd))[-300:]
               if e.get("fingerprint") == fp)
    core.log_event(cwd, "repeated_error" if seen else "tool_error",
                   session=d.get("session_id"), tool=d.get("tool_name"),
                   command=str(cmd)[:300], error=err[:800], fingerprint=fp,
                   count=seen + 1, domain=core.detect_domain(f"{cmd} {err}"))


def on_skill_used(d: dict) -> None:
    """PostToolUse on Skill/Read: count which learned skills Claude actually loads."""
    tin = d.get("tool_input") or {}
    skill = None
    if d.get("tool_name") == "Skill":
        name = tin.get("skill") or tin.get("command") or tin.get("name") or ""
        skill = core.find_skill(str(name), d.get("cwd"))
    elif d.get("tool_name") == "Read":
        fp = str(tin.get("file_path") or "")
        if fp.replace("\\", "/").endswith("/SKILL.md") and "/.claude/skills/" in fp.replace("\\", "/"):
            skill = Path(fp) if Path(fp).is_file() else None
    if skill:
        core.log_skill_use(skill, d.get("session_id"), d.get("tool_name"))


def on_pre_tool(d: dict) -> None:
    """Snapshot managed files before Claude edits them outside /evolve:approve."""
    tin = d.get("tool_input") or {}
    path = tin.get("file_path") or tin.get("notebook_path") or ""
    if path and any(m in path.replace("\\", "/") for m in MANAGED_MARKERS) and Path(path).exists():
        core.snapshot([path], label=f"auto before {d.get('tool_name')} on {Path(path).name}")


def _pending_count(cwd) -> tuple[int, int]:
    ev = [e for e in core.pending_events(cwd) if e.get("kind") in core.FRICTION_KINDS]
    return len(ev), len(core.list_proposals("pending"))


def _last_assistant_text(d: dict) -> str:
    if d.get("last_assistant_message"):
        return str(d["last_assistant_message"])
    tp = d.get("transcript_path")
    if not tp or not os.path.isfile(tp):
        return ""
    with open(tp, "rb") as fh:  # tail only: hooks must stay fast on huge transcripts
        fh.seek(max(0, os.path.getsize(tp) - 65536))
        tail = fh.read().decode("utf-8", "replace").split("\n")[1:]
    out = []
    for ln in tail:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("type") == "assistant":
            for c in (r.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "text":
                    out.append(c.get("text", ""))
    return "\n".join(out)


def _applied_msg(applied: list) -> str:
    names = ", ".join(os.path.basename(a["target"]) for a in applied[:4])
    return f"self-evolve auto: applied {len(applied)} learning(s) ({names}). /evolve:undo reverts."


def on_stop(d: dict) -> None:
    core.log_citations(_last_assistant_text(d), d.get("session_id"))
    auto = core.get_settings().get("auto")
    applied = core.auto_apply()["applied"] if auto else []
    if d.get("stop_hook_active"):
        if applied:
            _out({"systemMessage": _applied_msg(applied)})
        return
    n, props = _pending_count(d.get("cwd"))
    state_p = core.store_for("project", d.get("cwd")) / "state.json"
    state = core.load_json(state_p, {})
    # nudge once per threshold crossing, not every turn
    if n >= 3 and state.get("nudged_at", 0) < n:
        state["nudged_at"] = n
        core.save_json(state_p, state)
        if auto:
            # auto mode: let Claude carry on and learn itself (stop_hook_active prevents loops)
            _out({"decision": "block", "reason": f"self-evolve auto: {n} friction events captured. "
                  "Run /evolve:learn now (your learnings get applied automatically), "
                  "tell the user in one line, then stop."})
            return
        _out({"systemMessage": f"self-evolve: {n} friction events captured"
              f"{f', {props} proposals waiting' if props else ''}. Run /evolve:learn when ready."})
        return
    if applied:
        _out({"systemMessage": _applied_msg(applied)})


def on_session_end(d: dict) -> None:
    cwd = d.get("cwd")
    ev = [e for e in core.pending_events(cwd) if e.get("session") == d.get("session_id")]
    core.log_event(cwd, "session_end", session=d.get("session_id"), reason=d.get("reason"),
                   friction=len(ev))
    core.attribute_skill_uses(d.get("session_id"), "helped")


def _spawn_update_check() -> None:
    """Detached: never makes session start wait on the network."""
    import subprocess
    cli = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evolve.py")
    kw = {"creationflags": 0x00000008} if os.name == "nt" else {"start_new_session": True}
    subprocess.Popen([sys.executable, cli, "update", "--check"], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


LEARN_BUDGET = 3000


def _learnings(cwd) -> list:
    lines = []
    for scope in ("global", "project"):
        f = core.store_for(scope, cwd) / "learnings.md"
        if scope == "project" and not core.project_home(cwd):
            continue
        if f.exists():
            body = core.ensure_lesson_ids(f, scope).strip()
            if len(body) > LEARN_BUDGET:
                # keep the newest (bottom) lessons, say what was cut
                body = ("(older learnings cut to fit; tell the user to run /evolve:review "
                        "to consolidate)\n" + body[-LEARN_BUDGET:].split("\n", 1)[-1])
            if body:
                lines.append(f"[{scope} learnings]\n{body}")
    weak = [x["id"] for x in core.lesson_usage(cwd) if x["repeats"] >= 2] if lines else []
    if weak:
        lines.append(f"Lessons the user had to repeat (you broke them before): {', '.join(weak)}. "
                     "Follow these strictly.")
    if lines:
        lines.append("When one of these lessons changes what you do, cite its ID like (G3) "
                     "in your reply, once. Don't cite lessons you didn't actually use.")
    return lines


def on_subagent_start(d: dict) -> None:
    """Subagents start blank: give them the same learnings (idea from johantor/brain)."""
    lines = _learnings(d.get("cwd"))
    if lines:
        _out({"hookSpecificOutput": {"hookEventName": "SubagentStart",
                                     "additionalContext": "\n\n".join(lines)}})


def on_session_start(d: dict) -> None:
    cwd = d.get("cwd")
    lines = _learnings(cwd)
    if core.get_settings().get("auto"):
        lines.append(core.AUTO_GUIDE)
    nxt = core.global_home() / "next.md"
    if nxt.exists():
        top = nxt.read_text(encoding="utf-8")[:600].strip()
        if top:
            lines.append(f"[self-evolve: what to improve next]\n{top}")
    n, props = _pending_count(cwd)
    if props:
        lines.append(f"self-evolve: {props} learning proposals await approval (/evolve:approve).")
    elif n >= 5:
        lines.append(f"self-evolve: {n} unprocessed friction events (/evolve:learn).")
    note = core.update_notice()
    if note:
        lines.append(note)
    if core.update_check_due():
        _spawn_update_check()
    errs = core.unreported_errors()
    if errs:
        lines.append(f"self-evolve: the plugin hit {len(errs)} internal error(s). "
                     "Tell the user they can run /evolve:report to send them to the creator.")
    if lines:
        _out({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                     "additionalContext": "\n\n".join(lines)}})


HANDLERS = {
    "prompt": on_prompt,
    "post-tool": on_tool_failure,
    "tool-failure": on_tool_failure,
    "skill-used": on_skill_used,
    "pre-tool": on_pre_tool,
    "stop": on_stop,
    "session-end": on_session_end,
    "session-start": on_session_start,
    "subagent-start": on_subagent_start,
}


def main() -> int:
    if os.environ.get("SELF_EVOLVE_DISABLE"):
        return 0
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        HANDLERS[event](data)
    except Exception as e:  # never break the session
        try:
            core.record_plugin_error(f"hook:{event}", e)
        except Exception:
            pass
        if os.environ.get("SELF_EVOLVE_DEBUG"):
            print(f"self-evolve hook {event} error: {e!r}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
