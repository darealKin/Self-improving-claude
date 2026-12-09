---
description: Turn auto mode on/off. When on, Claude runs /evolve commands (learn, critic, review, next) by itself when it judges it useful. Your own learnings get auto-approved (undo with /evolve:undo).
argument-hint: "on | off | (blank = status)"
allowed-tools: Bash
---

Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py auto $ARGUMENTS` and show the result.

If it was turned ON, explain in 2-3 lines: from the next session, Claude may run /evolve:learn, /evolve:critic, /evolve:review and /evolve:next on its own judgement, and when friction piles up it learns at the end of the turn instead of only nudging. Your OWN learnings are also **auto-approved** at the end of each turn (snapshotted, `/evolve:undo` reverts). Imported/team learnings, anything that looks like a secret, and anything whose file changed since still wait for /evolve:approve. Turn it off with `/evolve:auto off`.
