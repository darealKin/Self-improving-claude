---
description: Roll back the last applied learning (or a chosen snapshot). The undo itself is undoable.
argument-hint: "[snapshot id]"
allowed-tools: Bash
---

# /evolve:undo

1. If no id was given ($ARGUMENTS empty), run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py snapshots` and show the last few; say which one will be restored (the newest) and ask the user to confirm.
2. On yes: `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py undo $ARGUMENTS`.
3. Report the files restored and the `redo_snapshot` id ("run /evolve:undo <that id> to redo").
