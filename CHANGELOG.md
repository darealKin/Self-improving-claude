# Changelog

All notable changes to kin-evolve. Format: [Keep a Changelog](https://keepachangelog.com), versioning: SemVer.

## [1.1.0] - 2026-12-09
### Added
- `/evolve:backfill` + `evolve.py backfill`: import corrections and tool errors from past Claude Code transcripts so learning from older chats carries over (idempotent).
- Author info (darealKin) in plugin and marketplace manifests.
### Changed
- Repo renamed to `darealKin/kin-evolve`; install line updated.

## [1.0.0] - 2026-12-09
### Added
- Capture hooks: UserPromptSubmit correction detector, PostToolUse/PostToolUseFailure error + repeat fingerprinting, PreToolUse auto-snapshot of managed files, Stop nudge, SessionStart learnings injection, SessionEnd summary.
- Commands: `/evolve:learn`, `/evolve:approve`, `/evolve:review`, `/evolve:undo`, `/evolve:critic`, `/evolve:stats`, `/evolve:digest`, `/evolve:status`.
- Agents: evolve-learner, evolve-critic, evolve-curator.
- Skills: `evolve` (routing + approval rules), `roblox-luau` pack + `roblox-learned` template.
- Proposal queue with diffs, ledger, snapshots (keep 50) with undoable undo, skill usage scoring.
- Marketplace manifest, 35 pytest tests (incl. <1 s hook timing), research comparison, credits.
