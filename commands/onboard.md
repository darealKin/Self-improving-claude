---
description: Make self-evolve about YOU. Imports your existing CLAUDE.md / rules / notes, asks a few questions, and proposes your personal profile, preferences and domain packs (all via approval).
argument-hint: "[optional path to a notes/preferences file to import]"
allowed-tools: Bash, Read, Glob, Grep, Write
---

# /evolve:onboard

Goal: turn the generic plugin into one that knows this user. Nothing is written without approval.

1. **Gather what already exists** (read, don't change):
   - `~/.claude/CLAUDE.md`, project `CLAUDE.md`, `~/.claude/rules/*.md`, `.claude/rules/*.md`
   - `~/.claude/self-evolve/learnings.md` (if any), file given in $ARGUMENTS (if any)
   - `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py backfill --days 60` then `... insights --days 60` to see their real friction + top `domains`.
2. **Ask at most 5 short questions** (one message), only for what you could not infer:
   what they mostly build, tools/engines, how they like answers (length, tone, language), hard rules ("never do X"), what annoys them most.
3. **Draft, then propose** (each via `evolve.py propose`, shown as diffs):
   - `~/.claude/skills/me/SKILL.md` — a `me` skill: who they are, what they build, how to talk to them, hard rules. Description must say "Use at the start of every task".
   - `~/.claude/self-evolve/learnings.md` (append) — short preference bullets (SessionStart injects this every session).
   - For each top domain: `~/.claude/skills/<domain>-learned/SKILL.md` from `${CLAUDE_PLUGIN_ROOT}/skills/evolve/learned-template.md` with their domain rules.
   - Do not duplicate what is already in CLAUDE.md; reference it instead.
4. Run the /evolve:approve flow. Finish with: "From now on /evolve:learn keeps this up to date; /evolve:undo if anything is off."
