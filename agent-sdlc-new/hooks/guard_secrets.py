#!/usr/bin/env python3
"""PreToolUse hook (Write|Edit|MultiEdit): block writes to secret-bearing files.
Reads hook JSON on stdin. Exit 2 + stderr message = block. Matches by basename/suffix, not substring.
"""
import json
import os
import re
import sys

SAFE_ENV = (".example", ".sample", ".template", ".dist")
SECRET_SUFFIX = (".pem", ".key", ".p12", ".pfx", ".jks")
SECRET_NAMES = {"credentials.json", "id_rsa", "id_ed25519", "service-account.json"}


def is_secret_path(path: str) -> bool:
    base = os.path.basename(path.replace("\\", "/")).lower()
    if base == ".env" or (base.startswith(".env.") and not base.endswith(SAFE_ENV)):
        return True
    return base in SECRET_NAMES or base.endswith(SECRET_SUFFIX)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    path = (data.get("tool_input") or {}).get("file_path", "")
    if path and is_secret_path(path):
        print(f"BLOCKED: {path} may hold secrets. Write a .env.example with placeholders instead.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
