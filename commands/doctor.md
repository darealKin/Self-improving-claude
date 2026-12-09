---
description: Health check for the evolve plugin - python, writable data folders, hooks config, data files, whether capture is working.
allowed-tools: Bash
---

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" doctor --cwd "$PWD"` and show the result. For each FAIL, give a one-line fix (e.g. install Python 3, fix folder permissions, unset SELF_EVOLVE_DISABLE, restore a broken JSON file from `/evolve:undo`).
