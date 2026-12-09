#!/bin/sh
# Run a self-evolve python script with whatever Python exists:
# python3 (Mac/Linux), python or py -3 (Windows / Git Bash).
# Usage: sh py.sh <script.py> [args...]
DIR=$(cd "$(dirname "$0")" && pwd)
S="$DIR/$1"; shift
works() { "$@" -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; }
case "$(uname -s 2>/dev/null)" in
  MINGW*|MSYS*|CYGWIN*) ORDER="python py python3" ;;   # Windows: python3 is often a Store stub
  *) ORDER="python3 python" ;;
esac
for c in $ORDER; do
  if [ "$c" = py ]; then
    if command -v py >/dev/null 2>&1 && works py -3; then exec py -3 "$S" "$@"; fi
  elif command -v "$c" >/dev/null 2>&1; then
    case "$ORDER" in python3*) exec "$c" "$S" "$@" ;; esac   # fast path on Mac/Linux
    if works "$c"; then exec "$c" "$S" "$@"; fi
  fi
done
echo "self-evolve: Python 3.8+ not found. Install it from https://python.org" >&2
exit 0   # never break the session
