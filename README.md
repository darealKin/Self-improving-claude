# kin-evolve 🧬

**Author:** [darealKin](https://github.com/darealKin)

A Claude Code plugin that makes Claude **learn from your sessions and get better over time**, without ever changing anything behind your back.

It merges the best ideas from 8 open-source self-improving plugins (see [CREDITS.md](CREDITS.md) and [research/COMPARISON.md](research/COMPARISON.md)) into one light plugin: **pure Python 3 stdlib, no services, no network, hooks run in ~35 ms.**

## What it does

| Stage | How |
|---|---|
| **Capture** | Hooks log friction: your corrections ("no that's wrong", "I told you", "again!!", CAPS), failed commands, repeated errors (fingerprinted), session summaries. |
| **Learn** | `/evolve:learn` → an agent filters the noise and distills events into **preferences**, **project rules** (`.claude/rules/`), **skills** (`SKILL.md`) and (rarely) CLAUDE.md lines. |
| **Approve** | Everything becomes a *proposal*. `/evolve:approve` shows the diff; you say yes / no / edit. Nothing is written without a yes. |
| **Rollback** | Every apply snapshots first. `/evolve:undo` restores — and the undo itself is undoable. Claude editing a rule/skill/CLAUDE.md directly is auto-snapshotted too. |
| **Curate** | `/evolve:review` merges duplicates, archives stale stuff, scores skills by how often they actually helped (with recency decay). |
| **Self-check** | `/evolve:critic` grades the last task 1–10 on correctness, completeness, following instructions, safety, quality, efficiency, and logs lessons. |
| **Scoped** | Global learnings in `~/.claude/` (`~/.claude/kin-evolve/`), project learnings in `<repo>/.claude/` — kept separate. |
| **Roblox-aware** | `roblox-kin` house rules (script headers, ErrorAlertHandler/ScriptWatchDog, AntiCheat, asset formats) routing to 8 bundled Roblox skills (luau, networking, datastores, simulator-economy, ui, characters, physics, studio-workflow) + 4 game-dev skills (game-feel, game-ui-ux, level-design, performance) from awesome-gamedev-agent-skills. Roblox lessons go into `~/.claude/skills/roblox-learned/SKILL.md`. |
| **Self-thinking** | `/evolve:next` reflects on what keeps breaking, weakest critic scores and rejected ideas, then says what to improve next (project, workflow, and the plugin itself). The top of it shows at the next session start. |

## Install

```text
/plugin marketplace add darealKin/kin-evolve
/plugin install evolve@kin-evolve
/evolve:backfill          # optional: learn from your past chats too
```

Local dev: `claude --plugin-dir /path/to/this/repo`

Requires `python3` (3.8+) on PATH. Nothing else.

## Commands

| Command | Does |
|---|---|
| `/evolve:learn [focus]` | Distill captured friction into proposals |
| `/evolve:approve [id…\|all]` | Review diffs, apply only what you say yes to |
| `/evolve:review` | Curate skills/rules: merge, archive, score |
| `/evolve:undo [snapshot]` | Roll back the last (or chosen) change |
| `/evolve:critic [task]` | Grade the last task and log lessons |
| `/evolve:stats [days]` | Counts, trends, top skills, critic average |
| `/evolve:digest [days]` | Weekly digest (saved to `~/.claude/kin-evolve/digests/`) — schedule with `/loop 7d /evolve:digest` |
| `/evolve:next [days]` | Self-reflection: what to improve next, with risks (what it could break) |
| `/evolve:status` | Paths + pending counts |
| `/evolve:backfill [days] [here]` | Import corrections/errors from **past chats** (before install). Safe to re-run |

## Does memory carry between chats?

Yes. Approved learnings live in files Claude Code loads every session: `learnings.md` (injected at SessionStart), `.claude/rules/*.md`, skills and CLAUDE.md. Chats from **before** install are picked up with `/evolve:backfill` (reads `~/.claude/projects/*/*.jsonl` locally). Note: cloud sessions start in a fresh container, so global `~/.claude` learnings only persist on your own machine; project learnings in `<repo>/.claude/` persist anywhere once committed.

## Hooks

| Event | Does | Cost |
|---|---|---|
| UserPromptSubmit | regex correction detector → event | ~35 ms |
| PostToolUse (Bash) / PostToolUseFailure | log failed commands, mark repeats | ~35 ms, only writes on failure |
| PreToolUse (Write/Edit) | snapshot managed rule/skill/CLAUDE.md before edit | only on managed files |
| Stop | one nudge when ≥3 events are waiting | — |
| SessionStart | inject your learnings.md (≤2 KB each) + pending count | — |
| SessionEnd | session summary record | — |

Hooks never block and always exit 0. `KIN_EVOLVE_DISABLE=1` turns capture off, `KIN_EVOLVE_DEBUG=1` prints hook errors.

## Data

```
~/.claude/kin-evolve/        proposals.json, ledger.jsonl, snapshots/, skills.json,
                             critic.jsonl, learnings.md, digests/, events.jsonl (non-project)
<repo>/.claude/kin-evolve/   events.jsonl, state.json, learnings.md
```
Add `.claude/kin-evolve/events.jsonl` to your project's `.gitignore` if you don't want logs committed.

## Develop

```bash
python3 -m pytest -q tests     # 38 tests, incl. "<1 s per hook" check
claude plugin validate .
```

## Credits
Bundles Roblox + game-dev skills from awesome-gamedev-agent-skills (Apache-2.0). Built on ideas from claude-smart, claude-skills/self-improving-agent, claude-coach-plugin, claude-self-improve, claude-code-plugin-automations, self-improving-skills, aprende-skill and learning-loop. Full list in [CREDITS.md](CREDITS.md). License: MIT © darealKin.
