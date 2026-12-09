---
name: evolve
description: How self-evolve stores and promotes learnings (preferences, .claude/rules, skills, CLAUDE.md), the approval rule, and when to record skill usage. Use when running any /evolve command, when the user corrects you and says "remember this", or when deciding where a lesson belongs.
---

# self-evolve operating rules

## The one hard rule
Never write to CLAUDE.md, `.claude/rules/`, any `SKILL.md`, or `learnings.md` directly to "learn" something.
Queue it with `evolve.py propose`, show the diff, and apply only after the user says yes (`/evolve:approve`).
Every apply snapshots first → `/evolve:undo` always works.

## Promotion ladder (evidence → durability)
| Evidence | Becomes | Where |
|---|---|---|
| 1 correction / stated preference | preference line | `learnings.md` (global or project) |
| same correction 2+ times, or project convention | rule | `.claude/rules/<topic>.md` (project) / `~/.claude/rules/<topic>.md` (global) |
| multi-step procedure that worked and will recur | skill | `.claude/skills/<name>/SKILL.md` or `~/.claude/skills/<name>/SKILL.md` |
| must apply to *every* turn, seen 3+ times | CLAUDE.md line | project `CLAUDE.md` or `~/.claude/CLAUDE.md` |
| tied to one domain (roblox, unity, web, python…) | section in a domain pack | `~/.claude/skills/<domain>-learned/SKILL.md` |

## Scope
- **Global** (`~/.claude/...`): about the user and how they like work done, any project.
- **Project** (`<repo>/.claude/...`): names, paths, frameworks, decisions specific to this repo.
- When unsure → project (smaller blast radius).

## Rule file format
```markdown
---
paths: ["src/**/*.ts"]   # optional: only load for these files
---
# <Topic>
- <Imperative, checkable instruction>. Why: <one line of evidence>.
```

## Skill file format
```markdown
---
name: kebab-name
description: What it does + WHEN to use it (trigger words). Under 300 chars.
---
# Title
## When to use
## Steps
## Gotchas
```

## Usage tracking (feeds /evolve:review scores)
When you used a learned skill and it clearly helped: `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py skill-use <path> --helped`.
If it was loaded but irrelevant/wrong: `skill-use <path>` (no --helped).

## Turning capture off
`SELF_EVOLVE_DISABLE=1` disables all hooks. Data: `~/.claude/self-evolve/` and `<project>/.claude/self-evolve/` (add the latter to .gitignore if you don't want it committed).
