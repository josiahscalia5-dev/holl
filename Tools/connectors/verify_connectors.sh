#!/bin/bash
# Bubble Wash Kingdom connector check (owner 2026-12-07 ~12:45). Light by default: reads config files only, starts nothing,
# installs nothing, never shows or copies tokens. Options: --live (reachability + MCP handshakes; only while no Unity / Blender
# job runs), --hook (compact summary for the SessionStart hook), --json.
# Usage from the project root:  bash Tools/connectors/verify_connectors.sh [--live|--hook|--json]
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/Tools/connectors/verify_connectors.py"
PY=""
for c in /c/Users/josia/Blender/blender-5.3.0-windows-x64/5.3/python/bin/python.exe /c/Users/josia/Blender/blender-*/*/python/bin/python.exe; do
  [ -x "$c" ] && { PY="$c"; break; }
done
if [ -z "$PY" ]; then
  # the plain 'python' on this PC can be the Microsoft Store alias (exit 49): test before use
  for c in py python3 python; do
    command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1 && { PY="$c"; break; }
  done
fi
if [ -z "$PY" ]; then
  UV=/c/Users/josia/DevTools/uv/uv.exe; command -v uv >/dev/null 2>&1 && UV=uv
  [ -x "$UV" ] || command -v "$UV" >/dev/null 2>&1 && exec "$UV" run --quiet --python 3.12 python -I "$SCRIPT" "$@"
  echo "BWK connectors check: no Python found - nothing checked (do not install anything; tell the lead)."
  exit 0
fi
exec "$PY" -I "$SCRIPT" "$@"
