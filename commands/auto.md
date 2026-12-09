---
description: Turn auto mode on/off. When on, Claude runs /evolve commands (learn, critic, review, next) by itself when it judges it useful. Applying learnings still needs your OK.
argument-hint: "on | off | (blank = status)"
allowed-tools: Bash
---

Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py auto $ARGUMENTS` and show the result.

If it was turned ON, explain in 2-3 lines: from the next session, Claude may run /evolve:learn, /evolve:critic, /evolve:review and /evolve:next on its own judgement, and when friction piles up it learns at the end of the turn instead of only nudging. It never applies, rejects or undoes anything without approval. Turn it off with `/evolve:auto off`.
