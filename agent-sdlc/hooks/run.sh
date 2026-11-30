#!/bin/sh
# Portable launcher: picks a working Python 3 (python3 on macOS/Linux, python on Windows).
# Usage: run.sh <hook_script.py>   (hook JSON arrives on stdin)
dir=$(dirname "$0")
for py in python3 python py; do
  if "$py" -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >/dev/null 2>&1; then
    exec "$py" "$dir/$1"
  fi
done
echo "agent-sdlc hook: no working Python 3 found on PATH" >&2
exit 1
