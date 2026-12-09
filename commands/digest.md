---
description: Weekly digest of what self-evolve learned, what got rejected or undone, and what keeps going wrong.
argument-hint: "[days, default 7]"
allowed-tools: Bash, Read
---

# /evolve:digest

N = $ARGUMENTS if it is a number, else 7.

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py stats --days <N> --cwd "$PWD"`, `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py proposals --all`, `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py skills`.
2. Write a short digest: **Learned** (applied this period), **Rejected/undone** (and why → avoid re-proposing), **Still hurting** (repeated errors with no rule yet), **Critic trend**, **Next suggestion** (one action, or run /evolve:next for the full self-reflection).
3. Save it to `~/.claude/self-evolve/digests/<YYYY-MM-DD>.md` (this is a log, not a rule, so no approval needed) and print it.
Tip: schedule it weekly with `/loop 7d /evolve:digest` or a scheduled task.
