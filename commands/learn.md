---
description: Distill captured friction (corrections, failed commands, repeated errors) into proposed preferences, rules and skills. Nothing is applied until you approve.
argument-hint: "[optional focus, e.g. 'testing stuff']"
allowed-tools: Bash, Read, Glob, Grep, Task
---

# /evolve:learn

Focus (optional): $ARGUMENTS

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py pending --cwd "$PWD"` and `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py paths --cwd "$PWD"`.
2. If there are 0 events, also review THIS conversation for corrections. If still nothing, say "Nothing new to learn" and stop.
3. Hand the events (and relevant recent conversation) to the **evolve-learner** agent. It returns a JSON list of candidate learnings.
   The regex capture is noisy on purpose: the agent must drop false positives ("no worries", normal questions).
4. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py insights --days 90` and skip anything matching `forgotten` or `rejected_recently` (the user already said no). Before proposing, Read the target file if it exists and Grep existing rules/skills so you **do not duplicate** — prefer updating an existing file (mode append, or a full rewrite with mode write).
5. For each kept learning, queue a proposal (content via stdin heredoc):
   `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py propose --target <abs path> --kind <preference|rule|skill|claude_md> --scope <global|project> --reason "<evidence, e.g. corrected 3x in 2 sessions>" [--mode append] <<'EVOLVE'` … `EVOLVE`
   Routing (see the evolve skill for full rules):
   - preference (how the user likes answers/work, any project) → `~/.claude/self-evolve/learnings.md` (append)
   - project fact/convention → `<project>/.claude/self-evolve/learnings.md` or `<project>/.claude/rules/<topic>.md`
   - repeatable procedure → `.claude/skills/<name>/SKILL.md` (project) or `~/.claude/skills/<name>/SKILL.md` (global)
   - domain-specific lessons (event `domain` set, e.g. roblox, unity, web, python) → append to `~/.claude/skills/<domain>-learned/SKILL.md` (create it from `${CLAUDE_PLUGIN_ROOT}/skills/evolve/learned-template.md`, replacing DOMAIN, if missing)
   - CLAUDE.md only for hard always-on rules, and only when seen 3+ times.
6. **Data flywheel:** for every `correction` event you judged, record your verdict: `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py label <ts>=true <ts>=false ...` (true = real correction you learned from, false = noise you dropped). This measures the detector on the user's own messages over time.
7. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py mark-learned --cwd "$PWD"`.
8. Show `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py proposals` output and tell the user to run **/evolve:approve** (or answer yes/no per id now — if they say yes right here, follow /evolve:approve steps).
