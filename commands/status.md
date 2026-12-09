---
description: Quick health check - pending events/proposals, data paths, hook status.
allowed-tools: Bash
---

Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py paths --cwd "$PWD"`, `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py pending --cwd "$PWD" | python3 -c "import json,sys;print(len(json.load(sys.stdin)),'pending events')"` and `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py proposals | grep -c '^## ' || true`. Report in 3 lines. Mention `SELF_EVOLVE_DISABLE=1` turns capture off.
