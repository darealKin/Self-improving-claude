---
description: Self-thinking - figure out what to improve next (in your project, your workflow and self-evolve itself) from errors, corrections, critic scores and rejections.
argument-hint: "[days, default 14]"
allowed-tools: Bash, Read, Grep, Glob, Task, Write
---

# /evolve:next

N = $ARGUMENTS if it is a number, else 14.

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py insights --days <N> --cwd "$PWD"`.
2. If `unprocessed_events` > 0, mention that /evolve:learn should run first (but continue).
3. Spawn the **evolve-advisor** agent with the insights JSON and the project path.
4. Show the user its answer. Save it to `~/.claude/self-evolve/next.md` (a notes file, not a rule, so no approval needed). SessionStart shows the top of it next time so it's not forgotten.
5. Ask which item to do now. Anything that would change CLAUDE.md, rules or skills still goes through proposals + /evolve:approve.
