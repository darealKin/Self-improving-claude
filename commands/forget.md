---
description: Remove a learning you no longer want (a preference line, rule, or learned skill section). Shown as a diff, applied only on yes, undoable.
argument-hint: "<what to forget, e.g. 'the always use tabs rule'>"
allowed-tools: Bash, Read, Grep, Glob
---

# /evolve:forget

What to forget: $ARGUMENTS

1. Grep for it in: `~/.claude/self-evolve/learnings.md`, `<project>/.claude/self-evolve/learnings.md`, `~/.claude/rules/*.md`, `.claude/rules/*.md`, `~/.claude/skills/*/SKILL.md`, `.claude/skills/*/SKILL.md`, `CLAUDE.md`, `~/.claude/CLAUDE.md`.
2. Show the matches (file + lines). If more than one could be meant, ask which.
3. Queue a proposal that writes the file **without** those lines (mode write, full new content via stdin). The reason MUST start with `forget:` (insights uses it):
   `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py propose --target <file> --kind <preference|rule|skill|claude_md> --scope <global|project> --reason "forget: $ARGUMENTS" <<'EVOLVE'` … `EVOLVE`
   If removing the lines would leave a skill empty, propose archiving it instead (see /evolve:review).
4. Show the diff and follow /evolve:approve. Also note it in the reason so `/evolve:learn` does not re-propose it: rejected/forgotten topics are listed by `evolve.py insights` under `rejected_recently`.
