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

## Lesson usage and duplicates
Also run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py lessons` and use it:
- `similar` pairs: propose **merging** each pair into one clearer lesson (keep the lower ID, drop the other).
- `usage`: lessons with 0 cites that are older than ~30 days are candidates to remove or reword. Lessons with many cites are working, so leave them alone. Citations are a hint, not proof: a rule can help without being cited, so ask before removing.
Merges and removals go through the normal proposal + approval flow.
- `repeats`: how often you corrected Claude on something a lesson already covered. With 2 or more, the lesson isn't working: propose rewording it to be sharper, or promoting it to a rule file / CLAUDE.md so it carries more weight.
