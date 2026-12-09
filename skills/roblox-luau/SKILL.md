---
name: roblox-luau
description: Roblox Studio + Luau knowledge pack for Kin's games - DataStores, RemoteEvents/anti-cheat, server authority, UI as instances, script headers, ErrorAlertHandler/ScriptWatchDog. Use for ANY Roblox, Luau, Studio, DataStore, RemoteEvent, ScreenGui or game-script task. Also read ~/.claude/skills/roblox-learned/SKILL.md for lessons kin-evolve learned.
---

# Roblox / Luau pack

Always also read **`~/.claude/skills/roblox-learned/SKILL.md`** if it exists — that is where `/evolve:learn` puts lessons from real sessions (they override the defaults below).

## Kin's script header (every script, bump VERSION on every edit)
```lua
-- VERSION: V1.0.0 (Created)
-- TYPE: ModuleScript | Script | LocalScript
-- NAME: <InstanceName>
-- PLACE IN: ServerScriptService | ServerStorage | StarterPlayerScripts | ...
```
- New scripts register with **ErrorAlertHandler** and **ScriptWatchDog**; add debug prints behind a DEBUG flag.
- Any new RemoteEvent/RemoteFunction or client-sent value → update **AntiCheat**.

## DataStores (never lose player data)
- Wrap every call in `pcall` with retry + exponential backoff; respect budget (`DataStoreService:GetRequestBudgetForRequestType`).
- Use `UpdateAsync` (not `SetAsync`) for player data; session-lock to stop dupes across servers.
- Save on `PlayerRemoving` **and** `game:BindToClose` (with a wait loop, Studio-safe).
- Version your data schema (`data.Version`) and migrate on load; give defaults for new fields.
- Anything buyable/earnable (passes, coins, auras, titles) must persist and be re-granted on join — check before calling work done.
- ProcessReceipt: return `PurchaseGranted` only after the save succeeded; idempotent by PurchaseId.

## Server authority / anti-cheat
- Client never decides currency, damage, cooldowns, positions of record. Server validates type, range, rate and distance of every remote arg.
- Rate-limit remotes per player; kick/log on impossible values via AntiCheat.
- No `loadstring`, no trusting `Humanoid` stats from client.

## Luau style
- `--!strict` where practical, typed function signatures, `local` everything, `task.wait/spawn/defer` (not `wait/spawn/delay`).
- Disconnect connections and `:Destroy()` on cleanup; use `Maid`/`Trove` pattern for lifetimes.
- ModuleScripts for shared logic; no circular requires.

## UI
- Build UI as real ScreenGui/Frame instances (Studio or .rbxmx), not code-generated; scripts only wire behaviour.
- Scale-based UDim2 + UIAspectRatioConstraint, mobile-first, respect `GuiService` safe insets; `ResetOnSpawn = false` for HUDs.

## Assets
- Models → `.rbxmx` / `.obj`, realistic; sounds and clothing → `.zip` for the user to upload, then use the asset IDs they send.

## Studio workflow
- Don't start playtests unless the user says so; if one is running, wait for it to stop.
- If Studio isn't connected, say "You're not connected" and add the task to the todo list.
