---
description: Open a visual dashboard of what self-evolve captured and learned - friction per day, kinds, learned skill scores, critic average.
argument-hint: "[days, default 14]"
allowed-tools: Bash
---

N = $ARGUMENTS if it is a number, else 14.

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" dashboard.py --days <N> --cwd "$PWD"`. It prints the file path (default `~/.claude/self-evolve/dashboard.html`). Everything is local, no network.
2. Open it for the user: macOS `open <file>`, Windows `start "" "<file>"`, Linux `xdg-open <file>`. If that fails, just give the path.
3. Add 1–2 lines on what stands out (e.g. "most friction is failed commands → /evolve:learn", "ui-rules scored 43 → /evolve:review").
