#!/bin/sh
# Cheap pre-check for PostToolUse(Skill|Read): only start Python when the
# payload is a Skill call or a SKILL.md read (most Reads are not).
DIR=$(cd "$(dirname "$0")" && pwd)
IN=$(cat)
case "$IN" in
  *'"Skill"'*|*SKILL.md*) printf '%s' "$IN" | sh "$DIR/py.sh" hook.py skill-used ;;
esac
exit 0
