# self-evolve — Research Comparison

Studied 2026-12-09. All repos shallow-cloned to `research/<name>/` (gitignored, not committed).
**No scripts, hooks or install scripts from these repos were executed** — read-only review.

## License check

| Repo | License | Can we copy code? |
|---|---|---|
| ReflexioAI/claude-smart | Apache-2.0 | ✅ yes (keep header + NOTICE) |
| alirezarezvani/claude-skills (self-improving-agent) | MIT | ✅ yes |
| netresearch/claude-coach-plugin | **Split**: code MIT, skill/docs content CC-BY-SA-4.0 | ✅ code (scripts) only. ⚠️ SKILL.md / references are CC-BY-SA (share-alike) → ideas only, rewrite |
| yiidtw/claude-self-improve | MIT | ✅ yes |
| C0ntr0lledCha0s/claude-code-plugin-automations (self-improvement) | MIT | ✅ yes |
| UniM0cha/self-improving-skills | MIT | ✅ yes |
| **New:** Hainrixz/aprende-skill | MIT | ✅ yes |
| **New:** robinslange/learning-loop | Apache-2.0 | ✅ yes, but retired + huge → ideas only |

Other GitHub search hits (TricorderKit, math-rsi, project-factory…) were off-target (note vaults / math / SDLC) — skipped.

---

## 1. ReflexioAI/claude-smart (Apache-2.0)
**What:** Captures every turn via hooks, then at session end (or `/claude-smart:learn`) an LLM extracts *user preferences* + *skills*, stores them in a local Reflexio backend, and injects relevant ones into future prompts.
**Hooks into CC:** Setup, SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, Stop, SessionEnd (all 7!) → Python package. Plus skill + dashboard.
**Good:** Clear preference vs skill split. Context injection at SessionStart/UserPrompt ("relevant learnings") is the right idea. Has citations (`cs_cite`) so you see *which* learning was used → usage tracking.
**Weak:** Heavy — needs Python ≥3.12, Node ≥20, a backend service + dashboard daemons started on SessionStart. Hooks on every tool call call into a service = latency risk. Auto-applies learnings, no approval gate. Install script downloads stuff.
**Steal:** Preference/skill taxonomy, "inject relevant learnings at SessionStart", citation → usage counter idea. **Not** the backend.

## 2. alirezarezvani/claude-skills → self-improving-agent (MIT)
**What:** Curates Claude's *auto-memory* (MEMORY.md). Skills: `/si:review`, `/si:promote` (memory → CLAUDE.md or `.claude/rules/`), `/si:extract` (pattern → SKILL.md), `/si:remember`, `/si:status`. Agents: memory-analyst, skill-extractor.
**Hooks:** PostToolUse `error-capture.sh` (bash, cheap), UserPromptSubmit `skill_router.py`.
**Good:** Best *promotion model*: memory → rule (`.claude/rules/*.md` with `paths:` frontmatter) → skill. Has rule + skill templates and `promotion-rules.md` (when something is worth promoting: seen ≥ N times, stable, actionable). Light hooks.
**Weak:** Relies on auto-memory existing; no friction detection of user corrections; no snapshot/undo; no scoring.
**Steal:** Promotion ladder + thresholds, rule/skill templates, `.claude/rules/` path-scoped rule format, error-capture hook shape.

## 3. netresearch/claude-coach-plugin (MIT code / CC-BY-SA content) — ⚠️ ARCHIVED
**What:** Regex friction detection (corrections, tone escalation, command failures) → SQLite events → fingerprint + aggregate → proposals → `/coach approve|reject|edit`.
**Hooks:** UserPromptSubmit (detect_signals pre), PostToolUse (tool), Stop (aggregate).
**Good:** Best *friction signal taxonomy* (direct negation, "I told you", "why did you", CAPS, `!!`, "again", ENOENT etc). Fingerprinting to dedupe the same lesson. Proper approval workflow with a ledger. Scope heuristics (global vs project).
**Weak:** Author retired it: regex-only signals are noisy ("no" in normal text). Successor (retro-skill) does one LLM pass over the transcript instead. Many Python scripts per hook.
**Steal:** Signal categories (rewrite our own regexes — the reference doc is CC-BY-SA), fingerprint/dedupe idea, approve/reject/edit flow, scope heuristic. **Lesson:** regex = cheap *candidate* capture only; real judgement happens in `/evolve:learn` with the LLM (hybrid).

## 4. yiidtw/claude-self-improve (MIT)
**What:** Logs every tool call to JSONL; `/self-improve:review` analyzes failures, git history, TODOs → proposes 3 fixes, implements best one as a PR.
**Hooks:** PostToolUse + PostToolUseFailure (log), Stop (nudge if > 20 calls).
**Good:** Simplest + fastest. Uses `PostToolUseFailure` event (clean failure signal). Stop hook is just a nudge (no work at stop).
**Weak:** Logs into plugin dir (lost on update!). No user-correction capture, no rules/skills output, no undo. "Nightly loop" is just docs.
**Steal:** PostToolUseFailure capture, stop-nudge pattern, "propose N, pick best" review format, PR-style digest idea for the weekly digest.

## 5. C0ntr0lledCha0s/…/self-improvement (MIT)
**What:** Self-critic agent + quality scorers (completeness, security, code-quality), `/review-my-work`, metrics, compliance tracking.
**Hooks:** PreToolUse (analyze before write), SessionStart (load learnings).
**Good:** `self-critic` agent with a rubric + numeric score — exactly what `/evolve:critic` needs. Learnings loaded at SessionStart.
**Weak:** Their own CRITICAL_REVIEW.md admits much is "documented but not wired". PreToolUse on every write = slow. Generic rubric (not Luau/Roblox aware).
**Steal:** Critic agent rubric structure (dimensions → 1-10 → "do better next time" log), metrics view idea for `/evolve:stats`.

## 6. UniM0cha/self-improving-skills (MIT)
**What:** Auto-distills reusable skills from sessions (skill-distiller agent + queue), curator lifecycle (active → stale → archived), usage counters, validator, **tar snapshot + rollback**.
**Hooks:** SessionStart (init), Stop (distill nudge), PreToolUse (backup skill before edit), PostToolUse (validate SKILL.md).
**Good:** Best *curation + rollback*: snapshot before every mutation, keep-N prune that never deletes the snapshot being restored, rollback is itself undoable, usage sidecar restored with the tree. SKILL.md validator.
**Weak:** Skills-only (no prefs/rules); distill may be auto (less approval); Python-heavy.
**Steal:** Snapshot/rollback design (rewrite simpler), lifecycle states + stale thresholds, SKILL.md validator, PreToolUse backup-before-edit.

## 7. Hainrixz/aprende-skill (MIT) — new find
**What:** Captures lessons in 4 categories (preference / mistake / pattern / project fact) with a **confirmation template** before saving; English + Spanish signal patterns.
**Good:** Very clean confirmation UX ("I noticed X, save as Y? yes/no/edit"). Multi-language triggers (Kin writes casual English — slang-friendly patterns help).
**Steal:** 4-category lesson format + confirmation prompt wording.

## 8. robinslange/learning-loop (Apache-2.0) — retired, ideas only
**Steal (idea):** Quality gate + duplicate check before anything is written; "recall what you know before searching".

---

## Hook-surface summary

| Event | Who uses it | self-evolve plan |
|---|---|---|
| SessionStart | smart, C0ntr, UniM0cha | Inject top learnings summary (tiny) + nudge if pending proposals |
| UserPromptSubmit | coach, smart, alirez | **Correction detector** (regex, < 50 ms) |
| PostToolUse / PostToolUseFailure | coach, yiidtw, alirez, UniM0cha | Failed command / error capture (only on failure, cheap) |
| Stop | coach, yiidtw, UniM0cha | Nudge only ("3 friction events — run /evolve:learn") |
| SessionEnd | smart | Flush session summary record (no LLM) |
| PreToolUse | C0ntr, UniM0cha | Snapshot guard when *Claude* edits a managed skill/rule outside the approval flow |

## Biggest takeaways
1. **Hybrid capture:** cheap regex hooks only *record candidates*; the LLM judges in `/evolve:learn` (coach's own retirement note proves pure regex is too noisy).
2. **Hooks must be dependency-light:** pure Python 3 stdlib (or bash), no daemons, no network. Target < 100 ms.
3. **Data lives outside the plugin dir** (`~/.claude/self-evolve/` and `<project>/.claude/self-evolve/`) so updates don't wipe it.
4. **Approval + snapshot are one pipeline:** propose → diff → yes/no → snapshot → apply → ledger.
5. Nobody is domain-aware — Roblox/Luau skill pack is our differentiator.

## Round 2 (Dec 2026)
| Repo | License | Taken | Skipped |
|---|---|---|---|
| johantor/brain | Apache-2.0 | capture-time scrub, SubagentStart loading, user-words-only rule, repeat detection | SQLite store + Node runtime (we stay stdlib Python), lesson IDs/citations (maybe later) |
| AmoghReddy45/autonomous-workstream | Apache-2.0 | none | runs agents with permission checks off; out of scope and risky |
