---
description: Show pending learning proposals as diffs and apply only the ones you say yes to (snapshot first, undoable).
argument-hint: "[id ... | all]"
allowed-tools: Bash, Read
---

# /evolve:approve

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py proposals` and show every diff to the user exactly (do not summarise away the diff).
2. Ask per proposal: **yes / no / edit**. Args given: $ARGUMENTS — if "all", still show diffs and ask one final "apply all? yes/no".
3. NEVER apply without an explicit yes in the user's reply for that id.
   - If a proposal shows **⚠ STALE** (or `apply` exits with `stale:`), the file was edited after it was proposed. Say so, show the current diff, and offer: merge the user's edits into a new proposal (preferred), apply anyway with `apply <id> --force` (only on an explicit yes), or reject.
   - yes → `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py apply <id>` (it snapshots the target first and logs the undo id)
   - no → `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py reject <id> --why "<reason if given>"`
   - edit → reject the old one, queue a corrected proposal with `propose`, show the new diff, ask again.
4. Finish with a one-line summary and remind: "/evolve:undo to roll back".
