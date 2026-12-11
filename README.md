# self-evolve 🧬

![version](https://img.shields.io/badge/version-2.11.1-blue)

**Make Claude Code improve itself, with you in control.**

self-evolve watches for the moments Claude gets it wrong (your corrections, failed commands, the same error twice), turns them into preferences, rules and skills, and **only applies what you approve**. Every change is snapshotted and undoable. It also grades its own work and thinks about what to improve next.

Pure Python 3 stdlib, no services, no network, no API keys. Hooks take about 35 ms.

> Author: [darealKin](https://github.com/darealKin) · License: MIT · Built on ideas from 8 open-source projects ([CREDITS](CREDITS.md), [research](research/COMPARISON.md)).

## Install

```text
/plugin marketplace add darealKin/Self-improving-claude
/plugin install evolve@evolve
/evolve:onboard            # make it about you (imports your CLAUDE.md, past chats, asks ≤5 questions)
```

Optional game-dev pack (Roblox Luau, networking, DataStores, economy, UI, physics, Studio + game feel, UI/UX, level design, performance):
```text
/plugin install evolve-gamedev@evolve
```

Needs Python 3.8+ (`python3`, `python` or `py` all work). On Windows, also Git for Windows (Claude Code runs hooks in Git Bash).

## How it works

```
 you work normally ──► hooks capture friction ──► /evolve:learn ──► proposals (diffs)
                                                                  │
          /evolve:undo ◄── snapshot ◄── apply ◄── you say "yes" ◄─┘
                                          │
     /evolve:critic grades work ──► /evolve:next reflects ──► shown at next session start
```

| Stage | What happens |
|---|---|
| **Capture** | Hooks log corrections ("no that's wrong", "I told you", "again!!", CAPS), failed commands, repeated errors (fingerprinted), session summaries. Each event is tagged with a domain (web, python, roblox, unity…). |
| **Learn** | `/evolve:learn`: an agent drops the false alarms and turns real friction into preferences, `.claude/rules/` files, `SKILL.md` skills, and rarely a CLAUDE.md line. |
| **Approve** | Everything is a proposal. `/evolve:approve` shows the diff and you say yes, no or edit. **Nothing is written without a yes.** |
| **Rollback** | Every apply is snapshotted first. `/evolve:undo` restores, and the undo itself can be undone. Direct edits to rules, skills or CLAUDE.md are auto-snapshotted too. |
| **Curate** | `/evolve:review` merges duplicates and archives stale items. Skills are scored **automatically**: each use counts, a correction within 20 min marks it as not helpful, and a clean session gives it credit. |
| **Self-critic** | `/evolve:critic` grades the last task 1–10 on correctness, completeness, instructions, safety, quality and efficiency, then logs lessons. |
| **Self-reflection** | `/evolve:next` covers what keeps breaking even after a fix, your weakest critic score, rejected ideas, unused skills, and what to improve in your project and in self-evolve itself. |
| **Personal** | `/evolve:onboard` builds your `me` skill and preferences. Domain lessons go into `~/.claude/skills/<domain>-learned/`. |
| **Scoped** | Global (`~/.claude/`) and per-project (`<repo>/.claude/`) learnings are kept separate. |

## Commands

| Command | Does |
|---|---|
| `/evolve:onboard [notes file]` | Personalize: import CLAUDE.md/rules/past chats, ask ≤5 questions, propose your profile |
| `/evolve:learn [focus]` | Distill captured friction into proposals |
| `/evolve:approve [id…\|all]` | Review diffs, apply only what you say yes to |
| `/evolve:forget <what>` | Remove a learning (diff + approval, undoable) |
| `/evolve:undo [snapshot]` | Roll back the last (or a chosen) change |
| `/evolve:review` | Curate skills/rules: merge, archive, score |
| `/evolve:critic [task]` | Grade the last task and log lessons |
| `/evolve:next [days]` | Self-reflection: what to improve next, with the risks |
| `/evolve:backfill [days] [here]` | Import friction from chats **before** install (safe to re-run) |
| `/evolve:dashboard [days]` | Visual dashboard (local HTML, light/dark): friction per day, kinds, skill scores, critic avg |
| `/evolve:stats [days]` | Counts, domains, top skills, critic average |
| `/evolve:digest [days]` | Weekly digest. Schedule it with `/loop 7d /evolve:digest` |
| `/evolve:status` | Paths + pending counts |
| `/evolve:export [project] [name]` | Zip your learned skills/rules/learnings to share with your team (refuses if it finds secrets) |
| `/evolve:import <zip> [global]` | Import a teammate's pack, every file becomes a proposal you approve (`.md` only, path-safe) |
| `/evolve:team setup\|sync` | Team mode: share **project** learnings through a shared git repo/folder; teammates' stuff comes in as proposals you approve. Personal globals never leave your PC |
| `/evolve:auto on\|off` | Auto mode: Claude runs learn/critic/review/next by itself when it judges it useful. Your own learnings get auto-approved (undoable); imported/team ones still wait for you |
| `evolve.py lessons` | Each lesson has an ID (G1 global, P1 project). Claude cites the ones it uses, so you see which lessons work and which are dead weight |
| `/evolve:report` | Send the plugin's own errors to the creator as a GitHub issue (preview first, opt-in) |
| `/evolve:update` | Check for a new version, see what's new, how to update |
| `/evolve:doctor` | Health check: python, data folders, hooks, capture working |

## Does memory carry between chats?
Yes. Approved learnings live in files Claude Code loads every session: `learnings.md` and the latest `/evolve:next` (injected at SessionStart), `.claude/rules/*.md`, skills and CLAUDE.md. Older chats are picked up with `/evolve:backfill`, which reads `~/.claude/projects/*/*.jsonl` locally. In cloud sessions the container is fresh each time, so commit project learnings (`<repo>/.claude/`) if you want them there.

## Hooks

| Event | Does |
|---|---|
| UserPromptSubmit | Correction detector, logs an event (no LLM). Measured on real-style messages: F1 0.98 on the tuning set, **0.90 on held-out messages** (`python3 scripts/eval_friction.py`) |
| PostToolUse (Skill / SKILL.md reads) | Counts which learned skills Claude actually uses (a shell pre-check skips ordinary reads) |
| PostToolUseFailure | Logs failed tool calls (Bash `Exit code N`, etc.) and marks repeats |
| PreToolUse (Write/Edit) | Snapshots managed rule/skill/CLAUDE.md files before an edit |
| Stop | One nudge when ≥3 events are waiting |
| SessionStart | Injects your learnings + "what to improve next" (≤2 KB) |
| SessionEnd | Session summary record |

Hooks never block and always exit 0.

| Env var | Effect |
|---|---|
| `SELF_EVOLVE_DISABLE=1` | Turn capture off |
| `SELF_EVOLVE_DEBUG=1` | Print hook errors |
| `SELF_EVOLVE_DOMAINS='{"blender":"\\bbpy\\b"}'` | Add your own domain tags |
| `SELF_EVOLVE_HOME` | Move the global store |

## Updates
- **Auto-update (recommended):** `/plugin` → Marketplaces → `evolve` → enable auto-update. Claude Code updates it at startup.
- **Otherwise:** once a day the plugin checks GitHub in the background (one plain GET of `plugin.json`, nothing about you is sent). When a newer version exists, the next session tells you what's new and to run `/plugin marketplace update evolve`. `/evolve:update --dismiss` silences that version; `SELF_EVOLVE_NO_UPDATE_CHECK=1` turns checking off.

## Error reports to the creator
If the plugin itself crashes, the error is saved locally (`~/.claude/self-evolve/plugin-errors.jsonl`) and the next session suggests `/evolve:report`. That shows you exactly what would be sent: error type, plugin file:line, version, OS and Python. Home paths, emails and long tokens are scrubbed. Nothing is sent until you say yes. It goes to this repo's Issues with the `auto-report` label. Failed commands in **your own** projects are never sent; they only feed `/evolve:learn`.

## Data

```
~/.claude/self-evolve/        proposals.json, ledger.jsonl, snapshots/, skills.json, critic.jsonl,
                             learnings.md, next.md, digests/
<repo>/.claude/self-evolve/   events.jsonl, state.json, learnings.md
```
Everything stays on your machine. Raw logs (`events.jsonl`, `state.json`) get their own `.gitignore` automatically so they are never committed; project `learnings.md` can be committed on purpose.

## Develop
Improve the detector: add real messages (label `friction` true/false) to `tests/data/friction_eval.jsonl`, run `python3 scripts/eval_friction.py`, tune the patterns in `evolve_core.py`. Never tune on `friction_holdout.jsonl`.

**Data flywheel:** every `/evolve:learn` records whether each captured correction was real or a false alarm (`~/.claude/self-evolve/friction_personal.jsonl`, stays on your machine). `python3 scripts/eval_friction.py --personal` shows how accurate the detector is on *your* messages; `/evolve:next` uses it to suggest tuning. Interrupting Claude (Esc) also counts as friction.

**Releasing an update** (this is what users get notified about):
1. `python3 scripts/bump.py X.Y.Z`. This sets the version everywhere (manifests, description tags, badge, GitHub About if `gh` is logged in) and adds a CHANGELOG stub.
2. Write the `- ` bullets under `## [X.Y.Z]` in `CHANGELOG.md`. Users see these as "What's new".
3. Merge to `main`. Once the `test` workflow passes on that commit, a GitHub Release `vX.Y.Z` is created automatically and users are notified within a day. If tests fail, nothing is released until a later push to `main` passes.

`python3 scripts/bump.py --check` (also run in CI) fails if any version is out of sync.


```bash
python3 -m pytest -q tests      # 113 tests (+ real Claude Code e2e with SELF_EVOLVE_E2E=1), incl. "<1 s per hook"
claude plugin validate .
claude plugin validate plugins/evolve-gamedev
```

## Credits
Ideas from claude-smart, claude-skills/self-improving-agent, claude-coach-plugin, claude-self-improve, claude-code-plugin-automations, self-improving-skills, aprende-skill and learning-loop. The optional `evolve-gamedev` pack bundles skills from awesome-gamedev-agent-skills (Apache-2.0). See [CREDITS.md](CREDITS.md).
