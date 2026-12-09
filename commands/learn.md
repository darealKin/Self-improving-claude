---
description: Distill captured friction (corrections, failed commands, repeated errors) into proposed preferences, rules and skills. Nothing is applied until you approve.
argument-hint: "[optional focus, e.g. 'datastore stuff']"
allowed-tools: Bash, Read, Glob, Grep, Task
---

# /evolve:learn

Focus (optional): $ARGUMENTS

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" pending --cwd "$PWD"` and `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" paths --cwd "$PWD"`.
2. If there are 0 events, also review THIS conversation for corrections. If still nothing, say "Nothing new to learn" and stop.
3. Hand the events (and relevant recent conversation) to the **evolve-learner** agent. It returns a JSON list of candidate learnings.
   The regex capture is noisy on purpose: the agent must drop false positives ("no worries", normal questions).
4. Before proposing, Read the target file if it exists and Grep existing rules/skills so you **do not duplicate** — prefer updating an existing file (mode append, or a full rewrite with mode write).
5. For each kept learning, queue a proposal (content via stdin heredoc):
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" propose --target <abs path> --kind <preference|rule|skill|claude_md> --scope <global|project> --reason "<evidence, e.g. corrected 3x in 2 sessions>" [--mode append] <<'KIN'` … `KIN`
   Routing (see the evolve skill for full rules):
   - preference (how Kin likes answers/work, any project) → `~/.claude/kin-evolve/learnings.md` (append)
   - project fact/convention → `<project>/.claude/kin-evolve/learnings.md` or `<project>/.claude/rules/<topic>.md`
   - repeatable procedure → `.claude/skills/<name>/SKILL.md` (project) or `~/.claude/skills/<name>/SKILL.md` (global)
   - anything Roblox / Luau / Studio / DataStore / UI → append to `~/.claude/skills/roblox-learned/SKILL.md` (create it from `${CLAUDE_PLUGIN_ROOT}/skills/roblox-kin/learned-template.md` if missing)
   - CLAUDE.md only for hard always-on rules, and only when seen 3+ times.
6. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" mark-learned --cwd "$PWD"`.
7. Show `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" proposals` output and tell Kin to run **/evolve:approve** (or answer yes/no per id now — if they say yes right here, follow /evolve:approve steps).
