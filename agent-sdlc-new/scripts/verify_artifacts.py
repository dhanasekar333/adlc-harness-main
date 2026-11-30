#!/usr/bin/env python3
"""Check that a stage produced its declared files (replaces scattered `test -f`).

Usage: verify_artifacts.py --stage plan --key ICSCP-8 [--min-bytes 1]
       verify_artifacts.py --files docs/K/plan.md docs/K/tasks.md
Exit 0 when all exist and are non-empty, 1 otherwise. Prints JSON.
"""
from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit, load_config, plugin_root, read_json  # noqa: E402


def check(paths, root, min_bytes=1) -> dict:
    missing, empty = [], []
    for pat in paths:
        full = str(Path(root) / pat)
        matches = glob.glob(full) if any(c in pat for c in "*?[") else ([full] if Path(full).exists() else [])
        if not matches:
            missing.append(pat)
            continue
        for m in matches:
            if Path(m).is_file() and Path(m).stat().st_size < min_bytes:
                empty.append(pat)
    return {"ok": not missing and not empty, "missing": missing, "empty": empty, "checked": list(paths)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage")
    ap.add_argument("--key")
    ap.add_argument("--files", nargs="*")
    ap.add_argument("--min-bytes", type=int, default=1)
    ns = ap.parse_args(argv)
    cfg = load_config()
    paths = list(ns.files or [])
    if ns.stage:
        if not ns.key:
            print("--key is required with --stage", file=sys.stderr)
            return 2
        pipe = read_json(plugin_root() / "pipeline" / "pipeline.json")
        stage = next((s for s in pipe["stages"] if s["id"] == ns.stage), None)
        if stage is None:
            print(f"unknown stage {ns.stage}", file=sys.stderr)
            return 2
        paths += [p.format(docs=cfg["docs_dir"], key=ns.key) for p in stage.get("produces", [])]
    res = check(paths, cfg["_root"], ns.min_bytes)
    emit(res)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
