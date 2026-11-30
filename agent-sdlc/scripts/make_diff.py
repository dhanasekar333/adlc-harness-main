#!/usr/bin/env python3
"""Write the change set as one file so read-only agents (no Bash tool) can review it with Read/Grep.

Output: docs/<KEY>/.raw/change.diff = committed diff vs base + staged + unstaged + full content of untracked files
(docs/ and ignored files excluded), plus docs/<KEY>/.raw/change-files.txt (one path per line).
Usage: make_diff.py --key ICSCP-8
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changed_files import changed  # noqa: E402
from sdlc_common import docs_path, emit, load_config, run  # noqa: E402

MAX_UNTRACKED = 200_000


def build(root, base, docs_dir) -> tuple:
    parts = []
    for ref in (base, f"origin/{base}"):
        if run(["git", "rev-parse", "--verify", "--quiet", ref], cwd=root)[0] == 0:
            parts.append(("committed vs " + ref, run(["git", "diff", f"{ref}...HEAD", "--", ".", f":(exclude){docs_dir}"], cwd=root)[1]))
            break
    parts.append(("staged", run(["git", "diff", "--cached", "--", ".", f":(exclude){docs_dir}"], cwd=root)[1]))
    parts.append(("unstaged", run(["git", "diff", "--", ".", f":(exclude){docs_dir}"], cwd=root)[1]))
    info = changed(root, base, False, docs_dir)
    for f in info["untracked"]:
        if f.startswith(docs_dir.rstrip("/") + "/") or f not in info["files"]:
            continue
        try:
            text = (Path(root) / f).read_text(encoding="utf-8")[:MAX_UNTRACKED]
        except (OSError, UnicodeDecodeError):
            text = "(binary or unreadable)"
        parts.append((f"untracked file {f}", "\n".join("+" + l for l in text.splitlines()) + "\n"))
    body = "".join(f"\n===== {title} =====\n{text}" for title, text in parts if text.strip())
    return body, info["files"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ns = ap.parse_args(argv)
    cfg = load_config()
    body, files = build(cfg["_root"], cfg["base_branch"], cfg["docs_dir"])
    raw = docs_path(cfg, ns.key) / ".raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / "change.diff").write_text(body, encoding="utf-8", newline="\n")
    (raw / "change-files.txt").write_text("\n".join(files) + "\n", encoding="utf-8", newline="\n")
    emit({"ok": True, "diff": str((raw / "change.diff").relative_to(cfg["_root"])), "files": len(files), "bytes": len(body)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
