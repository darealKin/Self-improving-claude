---
name: gamedev-router
description: Picks the right bundled game-dev skill for a task (Roblox Luau, RemoteEvents, DataStores, simulator economy, Roblox UI, characters, physics, Studio workflow, game feel, game UI/UX, level design, performance). Use at the start of any Roblox or game-dev task.
---

# Game-dev skill router

| Task | Load |
|---|---|
| Roblox scripts, services, Script/LocalScript/ModuleScript, typed Luau | `roblox-luau` |
| RemoteEvents/Functions, validation, rate limits, exploits | `roblox-networking` |
| Saving data, session locks, budgets, ProcessReceipt | `roblox-datastores` |
| Coins, rebirths, pets, eggs, upgrade curves, monetization numbers | `roblox-simulator-economy` |
| ScreenGui, HUD, shops, mobile/console layout | `roblox-ui` (+ `gamedev-game-ui-ux`) |
| Humanoids, animation, respawn, character lifecycle | `roblox-characters` |
| Raycasts, forces, network ownership, collisions | `roblox-physics` |
| Studio MCP, live place edits, verifying in Studio | `roblox-studio-workflow` |
| Juice, feedback, hit-stop, screen shake | `gamedev-game-feel` |
| Maps, flow, onboarding areas | `gamedev-level-design` |
| Lag, memory, mobile performance | `gamedev-performance-optimization` |

## Personal lessons win
If self-evolve has learned lessons for this domain, read `~/.claude/skills/<domain>-learned/SKILL.md` (e.g. `roblox-learned`) and any `~/.claude/rules/*.md` first. **The user's own rules and learned lessons override these bundled skills** when they conflict.
