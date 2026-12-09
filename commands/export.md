---
description: Package what Claude learned (learned skills, rules, learnings) into a zip to share with your team. Refuses if anything looks like a secret.
argument-hint: "[project] [name]"
allowed-tools: Bash
---

# /evolve:export

Args: $ARGUMENTS. If it contains "project", add `--project-only` (only this repo's learnings, not your personal global ones). A remaining word is the pack name.

1. Tell the user what will be included: run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" evolve.py export --dest "$PWD" [--project-only] [--name <name>] --cwd "$PWD"`.
2. Show the zip path and the file list from the manifest. Remind them: global learnings can be personal (how *they* like answers). Use `project` to share only team stuff.
3. If it refused because of a possible secret, show which file. Tell them to remove it (or `/evolve:forget` it) and export again. Never work around the check.
4. Teammates install it with `/evolve:import <zip>`.
