#!/usr/bin/env python3
"""List every file changed on this work: committed vs base + staged + unstaged + untracked.

Fixes the `git diff main...HEAD` blind spot (it ignores uncommitted work).
Usage: changed_files.py [--base main] [--ext ts,tsx] [--include-docs] [--lines]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit, load_config, run  # noqa: E402

IGNORED_PREFIXES = (".sdlc/", "node_modules/", ".next/", "__pycache__/")


def _lines(cwd, *args):
    rc, out, _ = run(["git", *args], cwd=cwd)
    return [l.strip() for l in out.splitlines() if l.strip()] if rc == 0 else []


def changed(root, base="main", include_docs=False, docs_dir="docs") -> dict:
    committed = []
    for ref in (base, f"origin/{base}"):
        rc, _, _ = run(["git", "rev-parse", "--verify", "--quiet", ref], cwd=root)
        if rc == 0:
            committed = _lines(root, "diff", "--name-only", f"{ref}...HEAD")
            break
    staged = _lines(root, "diff", "--name-only", "--cached")
    unstaged = _lines(root, "diff", "--name-only")
    untracked = _lines(root, "ls-files", "--others", "--exclude-standard")
    allf = sorted(set(committed + staged + unstaged + untracked))

    def keep(p):
        if p.startswith(IGNORED_PREFIXES):
            return False
        if "/.raw/" in "/" + p:  # docs/<KEY>/.raw/: raw tool output and change.diff, never committed
            return False
        return include_docs or not p.startswith(docs_dir.rstrip("/") + "/")

    return {"files": [f for f in allf if keep(f)], "committed": committed, "staged": staged,
            "unstaged": unstaged, "untracked": untracked}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None)
    ap.add_argument("--ext", default="")
    ap.add_argument("--include-docs", action="store_true")
    ap.add_argument("--lines", action="store_true", help="print one path per line")
    ns = ap.parse_args(argv)
    cfg = load_config()
    res = changed(cfg["_root"], ns.base or cfg["base_branch"], ns.include_docs, cfg["docs_dir"])
    if ns.ext:
        exts = tuple("." + e.strip().lstrip(".") for e in ns.ext.split(","))
        res["files"] = [f for f in res["files"] if f.endswith(exts)]
    if ns.lines:
        print("\n".join(res["files"]))
    else:
        emit(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
