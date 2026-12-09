---
description: Show what self-evolve captured and learned (events, proposals, skills, critic scores).
argument-hint: "[days, default 7]"
allowed-tools: Bash
---

# /evolve:stats

N = $ARGUMENTS if it is a number, else 7.

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" stats --days <N> --cwd "$PWD"` and `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" skills`.
Show a compact table: friction by kind, top domains, repeated errors, proposals pending/applied/rejected, undos, top 5 skills by score, average critic score + trend. Keep it short.
