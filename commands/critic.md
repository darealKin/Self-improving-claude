---
description: Grade the last task's work (1-10 per dimension) and log what to do better next time.
argument-hint: "[task to grade, default: the last one]"
allowed-tools: Bash, Read, Grep, Glob, Task
---

# /evolve:critic

1. Identify the last task in this conversation (or $ARGUMENTS) and the files it changed (`git diff --stat` if a repo).
2. Spawn the **evolve-critic** agent with: the original request, what was done, the diff. It returns JSON {scores, overall, issues, lessons}.
3. Show the user a short scorecard + the top 3 "do better next time".
4. Log it: `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py critic --score <overall> --task "<one line>" --lesson "<top lesson>" <<'EVOLVE'` <the JSON> `EVOLVE`
5. If a lesson is reusable (would apply to future tasks), offer to queue it as a proposal (kind critic → it goes to learnings.md or the matching <domain>-learned skill) — only via /evolve:approve.
