---
description: Quick health check - pending events/proposals, data paths, hook status.
allowed-tools: Bash
---

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" paths --cwd "$PWD"`, `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" pending --cwd "$PWD" | python3 -c "import json,sys;print(len(json.load(sys.stdin)),'pending events')"` and `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/evolve.py" proposals | grep -c '^## ' || true`. Report in 3 lines. Mention `SELF_EVOLVE_DISABLE=1` turns capture off.
