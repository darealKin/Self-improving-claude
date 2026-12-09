---
description: Send self-evolve's own crash/error reports to the plugin creator as a GitHub issue. Shows exactly what is sent first; nothing goes out without your OK.
allowed-tools: Bash
---

# /evolve:report

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py report`.
2. If `count` is 0: say "No plugin errors to report 🎉" and stop.
3. Show the user the **title and body exactly** and say: it only has error names, plugin file:line, version, OS and Python. No prompts, code, file contents or paths with their name.
4. Ask: send it? (yes / no).
   - yes, and `gh` is installed and logged in: `gh issue create --repo darealKin/Self-improving-claude --title "<title>" --label auto-report --body-file -` (body via stdin). If the label doesn't exist, retry without `--label`.
   - yes, no `gh`: give them the `url` to open (it pre-fills the issue; they click Submit).
   - Then run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py report --sent`.
   - no: run `report --sent` only if they want to stop being reminded.
5. Note: this is only for bugs in the plugin itself. Failed commands in the user's own projects stay private and only feed /evolve:learn.
