---
description: Check if a newer self-evolve version is out, show what's new, and how to update.
allowed-tools: Bash
---

Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py update --check`.
- If `notice` is empty: "You're on the latest (v<installed>)."
- Else show installed → latest, the `notes` (what's new), and the steps:
  1. `/plugin marketplace update evolve`
  2. restart Claude Code
  Tip: turn on auto-update in `/plugin` → Marketplaces → evolve so this happens by itself.
- If the user says "not now / stop telling me": run `... update --dismiss` (silences this version only).
- If `error` is set: couldn't reach GitHub (offline?), try later.
