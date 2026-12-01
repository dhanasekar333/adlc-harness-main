#!/usr/bin/env python3
"""Run static checks (lint, typecheck, format, build) + secret scan; write checks-summary.json.

Read-only checks run in parallel threads. Auto-fixing is a separate, explicit step in the
sdlc-checks skill so concurrent writers never race.
Usage: run_checks.py --key ICSCP-8 [--only lint-frontend,build-frontend]
"""
from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capabilities import detect  # noqa: E402
from changed_files import changed  # noqa: E402
from sdlc_common import docs_path, emit, fmt, load_config, load_worktree_env, run, write_json  # noqa: E402
from secret_scan import scan_files  # noqa: E402
import check_structure  # noqa: E402

FRONTEND_EXT = (".ts", ".tsx", ".js", ".jsx", ".css", ".scss", ".json")
BACKEND_EXT = (".py",)


def applies(name, files, cfg) -> bool:
    if name.endswith("-frontend"):
        return any(f.endswith(FRONTEND_EXT) for f in files)
    if name.endswith("-backend"):
        return any(f.endswith(BACKEND_EXT) for f in files)
    return True


def one(name, entry, cfg, caps, files, wt_env) -> dict:
    if not applies(name, files, cfg):
        return {"status": "na", "reason": "no files in scope changed"}
    missing = [r for r in entry.get("requires", []) if not caps.get(r)]
    if missing:
        return {"status": "skipped", "reason": f"tooling absent: {', '.join(missing)}"}
    if name.endswith("-frontend") and not caps.get("node_modules"):
        return {"status": "blocked", "reason": "frontend dependencies not installed (node_modules missing)"}
    cwd = Path(cfg["_root"]) / fmt(entry.get("cwd", "."), cfg)
    env = {**os.environ, **wt_env}
    rc, out, err = run(fmt(entry["cmd"], cfg), cwd=cwd, env=env, timeout=entry.get("timeout", 900))
    tail = "\n".join((out + "\n" + err).strip().splitlines()[-15:])
    if rc == 127:
        return {"status": "blocked", "reason": err.strip()}
    return {"status": "pass" if rc == 0 else "fail", "exit_code": rc, "tail": "" if rc == 0 else tail}


def run_all(key, cfg, only=None) -> dict:
    root = cfg["_root"]
    caps = detect(root, cfg["frontend_dir"], cfg["backend_dir"])
    wt_env = load_worktree_env(root)
    files = changed(root, cfg["base_branch"], False, cfg["docs_dir"])["files"]
    entries = {n: e for n, e in cfg["checks"].items() if not only or n in only}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {n: pool.submit(one, n, e, cfg, caps, files, wt_env) for n, e in entries.items()}
        checks = {n: f.result() for n, f in futs.items()}
    if not only or "structure" in only:
        if files:
            res = check_structure.scan(root, files, cfg["frontend_dir"], cfg["backend_dir"])
            checks["structure"] = {"status": "pass" if res["ok"] else "fail", "count": res["count"],
                                   "violations": res["violations"],
                                   "reason": "" if res["ok"] else f"{res['count']} structure violation(s)"}
        else:
            checks["structure"] = {"status": "na", "reason": "no files changed"}
    secret = scan_files(root, changed(root, cfg["base_branch"], True, cfg["docs_dir"])["files"])
    summary = {"changed_files": len(files), "checks": checks, "secret_scan": secret}
    write_json(docs_path(cfg, key) / "checks-summary.json", summary)
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--only", default="")
    ns = ap.parse_args(argv)
    cfg = load_config()
    res = run_all(ns.key, cfg, [x for x in ns.only.split(",") if x] or None)
    emit({"checks": {n: c["status"] for n, c in res["checks"].items()},
          "secret_findings": len(res["secret_scan"]["findings"])})
    return 0


if __name__ == "__main__":
    sys.exit(main())
