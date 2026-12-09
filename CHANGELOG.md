# Changelog

All notable changes to self-evolve. Format: [Keep a Changelog](https://keepachangelog.com), versioning: SemVer.

## [2.11.1] - 2026-12-09
### Fixed
- Windows: `/evolve:approve` and other commands could crash on the ⚠ symbol instead of showing your proposals.
- Windows: importing the same pack twice no longer creates duplicate proposals (line-ending mismatch).

## [2.11.0] - 2026-12-09
### Changed
- **Auto mode now auto-approves.** With `/evolve:auto on`, your own learnings are applied by themselves at the end of each turn, and Claude tells you what changed. `/evolve:undo` reverts any of them.
- These still wait for your manual approval:
  - learnings from teammates or imported packs
  - anything that looks like a secret
  - anything whose file changed since the learning was made

## [2.10.0] - 2026-12-09
### Added
- **Repeat detection**: when you correct Claude on something a lesson already covers, that lesson gets marked as "broken again".
  - Lessons broken 2+ times are flagged at the start of every session, so Claude follows them strictly.
  - They show in a new "Broken again" column on the dashboard.
  - `/evolve:review` offers to reword them or promote them to a rule so they carry more weight.

## [2.9.0] - 2026-12-09
### Added
- **Lesson IDs**: every lesson in your learnings gets an ID (`G1` global, `P1` project). Claude cites the ID when a lesson changes what it does, so you can see which lessons actually get used.
- `/evolve:review` now merges near-duplicate lessons and flags lessons that never get used (it asks before removing anything).
- The dashboard has a lessons table showing how often each one was used.

## [2.8.1] - 2026-12-09
### Fixed
- When your learnings file got long, Claude saw the oldest lessons and silently lost the newest ones. Now it keeps the newest and tells you to run `/evolve:review` to clean up.
- The friction detector now catches "come on, read the error" and "dont put it in X" style corrections.

## [2.8.0] - 2026-12-09
### Added
- **Auto mode** (`/evolve:auto on|off`, off by default): Claude runs learn, critic, review and next on its own judgement. When friction piles up it learns at the end of the turn instead of only nudging you. It still never applies anything without your OK.
- Subagents now load your learnings too.
### Security
- Secrets (API keys, tokens, Roblox cookies, private keys) and e-mail addresses are scrubbed from captured messages before they're written to disk.
- The learner only takes lessons from your own words, never from tool output or files. A repeated mistake strengthens the existing lesson instead of creating a duplicate.

## [2.7.0] - 2026-12-09
### Added
- **Team mode** (`/evolve:team`): share a project's learnings with your team through a shared repo. Teammates' learnings arrive as proposals you approve.
- **Export / import** packs of learned skills and rules. Packs are checked for secrets and only `.md` files are allowed.
- **Dashboard** (`/evolve:dashboard`): a local page showing friction over time, skill scores and critic results.
- **Automatic skill scoring**: skills that keep getting followed by friction show up as hurting, and the rest as helping.
- Pressing Esc to interrupt Claude now counts as friction it learns from.
### Changed
- The friction detector is more accurate (F1 0.98 on tuning data, 0.90 on held-out data). It no longer gets tripped by long specs, quoted text or a casual "fix it".
- GitHub's language bar no longer lists the bundled gamedev skills as Luau.

## [2.6.0] - 2026-12-09
### Fixed
- Works on Windows: hooks and commands now find Python as `python3`, `python` or `py`. Before this, the plugin could silently do nothing on Windows.
- Two Claude chats open at once can no longer lose each other's proposals or skill stats, and a proposal can't be applied twice.
- Approving an old proposal no longer wipes edits you made to that file after it was proposed. It warns you (⚠ STALE) and asks first.
### Changed
- Tested end-to-end in real Claude Code. Removed a hook that slowed every Bash command for no benefit.
- `/evolve:doctor` warns on Windows if Git Bash is missing.

## [2.5.0] - 2026-12-09
### Added
- One overall version: `VERSION` file + `scripts/bump.py` updates every manifest, the version tag in each description, the README badge and the GitHub "About" box. CI fails if anything is out of sync.
- GitHub Releases are created automatically for each new version (with its CHANGELOG notes).

## [2.4.0] - 2026-12-09
### Added
- Update notices: once a day a background check reads the latest version from GitHub; the next session shows "update available" with the new CHANGELOG bullets and how to update. `/evolve:update` to check now, `--dismiss` to silence a version, `SELF_EVOLVE_NO_UPDATE_CHECK=1` to turn off.
- README: how to release an update and how to enable auto-update.

## [2.3.0] - 2026-12-09
### Added
- Plugin error reporting: hook and CLI crashes are logged locally (scrubbed, plugin stack frames only), the next session suggests `/evolve:report`, which previews a grouped GitHub issue and files it on the creator's repo only after the user says yes (`gh` or a prefilled link). Issue template + `auto-report` label.

## [2.2.0] - 2026-12-09
### Added
- `/evolve:doctor` + `evolve.py doctor`: health checks (python, writable stores, hooks.json, data files, capture status).
- `/evolve:forget`: remove a learning via an approved, undoable diff.
- `/evolve:learn` skips forgotten and recently rejected topics (`insights.forgotten`).
- GitHub Actions CI: tests on Linux, Windows and macOS (Python 3.10 and 3.13).
### Fixed
- Misleading 1.1.0 changelog entry.

## [2.1.0] - 2026-12-09
### Changed
- Marketplace name is now `evolve` (install: `evolve@evolve`, `evolve-gamedev@evolve`).
- Renamed **kin-evolve → self-evolve** (marketplace, data folders `~/.claude/self-evolve/` and `<repo>/.claude/self-evolve/`, env vars `SELF_EVOLVE_*`). Existing `kin-evolve` data folders are moved automatically. Commands are unchanged (`/evolve:*`).

## [2.0.1] - 2026-12-09
### Fixed
- Raw event logs could be committed by accident: the project store now writes its own `.gitignore` (events.jsonl, state.json) on first log. Removed an accidentally committed test log from the repo.

## [2.0.0] - 2026-12-09
### Changed (breaking)
- Core plugin is now **generic and public-ready**: no personal or Roblox-specific rules inside. Roblox detection became general **domain tagging** (roblox, unity, godot, unreal, web, python, rust, go, data, devops, plus custom tags via `SELF_EVOLVE_DOMAINS`); events use `domain` instead of `roblox`.
- Domain lessons go to `~/.claude/skills/<domain>-learned/SKILL.md` (generic template).
- Roblox and game-dev skills moved to an **optional** second plugin `evolve-gamedev` in the same marketplace, with a new `gamedev-router` skill.
- Agents (learner, critic, curator, advisor) rewritten to be user-agnostic. The critic grades against the user's own rules and learned skills.
### Added
- `/evolve:onboard`: personalize by importing CLAUDE.md/rules/past chats, asking ≤5 questions and proposing a `me` skill, preferences and domain packs.
### Removed
- personal house-rules skill (personal content belongs in each user's own `~/.claude`, created via `/evolve:onboard`).

## [1.2.0] - 2026-12-09
### Added
- Bundled 8 Roblox skills + 4 game-dev discipline skills from awesome-gamedev-agent-skills (Apache-2.0, LICENSE/NOTICE in `third_party/`).
- `/evolve:next` + `evolve-advisor` agent + `evolve.py insights`: self-reflection on what to improve next (still-failing errors after a fix, weakest critic dimension, rejected ideas, unused skills, Roblox retention/monetization angle, plugin self-improvement). Saved to `next.md` and surfaced at SessionStart.
### Changed
- House Roblox skill renamed `roblox-luau` → a personal house-rules skill (now also routes to the bundled skills); bundled skills follow its precedence.

## [1.1.0] - 2026-12-09
### Added
- `/evolve:backfill` + `evolve.py backfill`: import corrections and tool errors from past Claude Code transcripts so learning from older chats carries over (idempotent).
- Author info (darealKin) in plugin and marketplace manifests.
### Changed
- Install line updated to the planned repo name (later reverted: the repo stays `darealKin/Self-improving-claude`).

## [1.0.0] - 2026-12-09
### Added
- Capture hooks: UserPromptSubmit correction detector, PostToolUse/PostToolUseFailure error + repeat fingerprinting, PreToolUse auto-snapshot of managed files, Stop nudge, SessionStart learnings injection, SessionEnd summary.
- Commands: `/evolve:learn`, `/evolve:approve`, `/evolve:review`, `/evolve:undo`, `/evolve:critic`, `/evolve:stats`, `/evolve:digest`, `/evolve:status`.
- Agents: evolve-learner, evolve-critic, evolve-curator.
- Skills: `evolve` (routing + approval rules), `roblox-luau` pack + `roblox-learned` template.
- Proposal queue with diffs, ledger, snapshots (keep 50) with undoable undo, skill usage scoring.
- Marketplace manifest, 35 pytest tests (incl. <1 s hook timing), research comparison, credits.
