# Credits

self-evolve was built after studying these projects (see `research/COMPARISON.md`).
All **code** was written fresh for self-evolve. The only copied files are the bundled skills listed in *Bundled third-party content* below.

| Project | License | What we took (ideas / design) |
|---|---|---|
| [ReflexioAI/claude-smart](https://github.com/ReflexioAI/claude-smart) | Apache-2.0 | Preference vs skill split; inject learnings at SessionStart; usage citation → skill-use counter |
| [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) (self-improving-agent) | MIT | Promotion ladder (memory → rule → skill), `.claude/rules/` path-scoped format, rule/skill templates, PostToolUse error capture |
| [netresearch/claude-coach-plugin](https://github.com/netresearch/claude-coach-plugin) | MIT (code) / CC-BY-SA-4.0 (content) | Friction signal categories (negation, prior-instruction, tone, repetition), fingerprint dedupe, approve/reject/edit flow, scope heuristic. Regexes were rewritten from scratch; no CC-BY-SA text reused. Their retirement note inspired the hybrid regex-capture + LLM-judge design. |
| [yiidtw/claude-self-improve](https://github.com/yiidtw/claude-self-improve) | MIT | PostToolUseFailure capture, Stop-hook nudge pattern, digest/"propose N" review format |
| [C0ntr0lledCha0s/claude-code-plugin-automations](https://github.com/C0ntr0lledCha0s/claude-code-plugin-automations) (self-improvement) | MIT | Self-critic agent with per-dimension numeric rubric; metrics view |
| [UniM0cha/self-improving-skills](https://github.com/UniM0cha/self-improving-skills) | MIT | Snapshot before every mutation, keep-N prune that protects the restore source, undo-is-undoable, skill lifecycle (active/stale/archived), backup before skill edit |
| [Hainrixz/aprende-skill](https://github.com/Hainrixz/aprende-skill) | MIT | Lesson categories + yes/no/edit confirmation UX |
| [robinslange/learning-loop](https://github.com/robinslange/learning-loop) | Apache-2.0 | Duplicate/quality gate before writing a learning |

## Bundled third-party content

| Project | License | Copied into self-evolve |
|---|---|---|
| [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) by Abhishek Barali and contributors (via fork darealKin/awesome-gamedev-agent-skills @ 523eb36) | Apache-2.0 | `plugins/evolve-gamedev/skills/roblox-{luau,networking,datastores,simulator-economy,ui,characters,physics,studio-workflow}/` and `plugins/evolve-gamedev/skills/gamedev-{game-feel,game-ui-ux,level-design,performance-optimization}/` |

Changes made (Apache-2.0 §4b): the 4 discipline skills were renamed with a `gamedev-` prefix (folder + `name:` field); Codex-only `agents/openai.yaml` files were removed; a new `gamedev-router` skill (our own) was added; otherwise unmodified. Their LICENSE and NOTICE are kept in `plugins/evolve-gamedev/third_party/awesome-gamedev-agent-skills/`.

Thanks to all the authors.

## johantor/brain (Apache-2.0)
Ideas adapted (reimplemented in Python, no code copied): scrubbing secrets/e-mails at capture time, loading learnings into subagents (SubagentStart), learning only from the user's own words, and treating a repeated mistake as a signal to strengthen an existing lesson. https://github.com/johantor/brain
