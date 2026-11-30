#!/usr/bin/env python3
"""Detect files changed outside the `Files:` lists of tasks.md (implementer scope check).

A changed file is in scope when it matches a task's `Files:` entry (exact path, glob, or directory prefix) or sits in the
same folder as one (the implementer may add new files beside listed ones). Out-of-scope files are reported, never fixed.
Usage: check_scope.py --key K [--tasks T-001,T-002]   (default: all tasks; pass the tasks finished so far)
Exit 0 always; read `out_of_scope`. The orchestrator reports them to the user and does not advance on a non-empty list.
"""
from __future__ import annotations

import argparse
import fnmatch
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changed_files import changed  # noqa: E402
from check_tasks import parse  # noqa: E402
from sdlc_common import docs_path, emit, load_config  # noqa: E402


def in_scope(path: str, allowed) -> bool:
    p = PurePosixPath(path.replace("\\", "/"))
    for a in allowed:
        is_dir = a.strip().endswith("/")
        a = a.replace("\\", "/").strip().rstrip("/")
        if not a:
            continue
        if p.as_posix() == a or fnmatch.fnmatch(p.as_posix(), a) or p.as_posix().startswith(a + "/"):
            return True
        if not is_dir and PurePosixPath(a).parent == p.parent and "*" not in a:
            return True
    return False


def check(files, tasks, only=None) -> dict:
    sel = [t for t in tasks if not only or t["id"] in only]
    allowed = [f for t in sel for f in t["files"]]
    out = sorted(f for f in files if not in_scope(f, allowed))
    return {"tasks": [t["id"] for t in sel], "allowed": allowed, "out_of_scope": out, "ok": not out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--tasks", default="")
    ns = ap.parse_args(argv)
    cfg = load_config()
    text = (docs_path(cfg, ns.key) / "tasks.md").read_text(encoding="utf-8")
    files = changed(cfg["_root"], cfg["base_branch"], False, cfg["docs_dir"])["files"]
    emit(check(files, parse(text), [t for t in ns.tasks.split(",") if t] or None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
