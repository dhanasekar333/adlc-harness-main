#!/usr/bin/env python3
"""PostToolUse hook (Write|Edit): format edited .py files with ruff if available. Never blocks."""
import json
import shutil
import subprocess
import sys


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    path = (data.get("tool_input") or {}).get("file_path", "")
    if path.endswith(".py") and shutil.which("ruff"):
        subprocess.run(["ruff", "format", path], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
