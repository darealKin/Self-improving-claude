---
description: Import corrections and errors from your PAST Claude Code chats (before self-evolve was installed) so old lessons carry over. Then run /evolve:learn.
argument-hint: "[days, default 30] [here]"
allowed-tools: Bash
---

# /evolve:backfill

Args: $ARGUMENTS — N = first number (default 30); if it contains "here", add `--here` (only this project).

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py backfill --days <N> [--here] --cwd "$PWD"`.
2. Report: files scanned, corrections and errors imported (safe to re-run, already-imported messages are skipped).
3. If anything was imported, suggest **/evolve:learn** next. Nothing is changed until you approve.
