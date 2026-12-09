---
description: Curate learned skills and rules - merge duplicates, archive stale ones, score skills by how often they helped.
allowed-tools: Bash, Read, Glob, Grep, Task
---

# /evolve:review

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py skills` (automatic scores: helped vs hurt outcomes with recency decay; stale = unused 30+ days).
2. Glob `~/.claude/skills/*/SKILL.md`, `.claude/skills/*/SKILL.md`, `~/.claude/rules/*.md`, `.claude/rules/*.md`, and both `learnings.md` files.
3. Spawn the **evolve-curator** agent with that list. It returns: duplicates to merge, contradictions, stale/low-score items to archive, vague rules to sharpen.
4. Turn each recommendation into proposals (merge = write merged file + archive the others by moving content into `~/.claude/self-evolve/archive/<name>.md` via a write proposal and replacing the original with an empty-stub proposal; never delete outright).
5. Show a table: skill | uses | helped | hurt | score | action. Then go through /evolve:approve.
6. After applying archives, run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py skill-state <path> archived`.
