#!/usr/bin/env python3
"""Run one test tier (unit | api | e2e) from sdlc.config.json and write its summary.

Usage: run_tier.py --tier unit --key ICSCP-8 [--dry-run]
Writes docs/<KEY>/tests-summary.json (merged per tier) and raw output under docs/<KEY>/.raw/.
Statuses per tier: ran | blocked (env problem, never tolerated) | not_configured (tooling absent).
Exit code is always 0; the verdict is computed by gates.py.
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capabilities import detect  # noqa: E402
from parse_results import merge, parse_file  # noqa: E402
from sdlc_common import (docs_path, emit, fmt, load_config, load_worktree_env,  # noqa: E402
                         read_json, run, write_json)

ENV_URL = {"frontend": "BASE_URL", "backend": "API_BASE_URL"}


def server_url(cfg, kind, wt_env) -> str:
    port = wt_env.get(f"PORT_{kind.upper()}") or cfg["ports"][kind]
    return os.environ.get(ENV_URL[kind]) or wt_env.get(ENV_URL[kind]) or f"http://localhost:{port}"


def reachable(url: str, timeout=2.0) -> bool:
    u = urlparse(url)
    try:
        with socket.create_connection((u.hostname or "localhost", u.port or (443 if u.scheme == "https" else 80)), timeout):
            return True
    except OSError:
        return False


def manages_own_server(entry, cfg) -> bool:
    """True when the tool starts the server itself (Playwright `webServer`), so it need not be up beforehand."""
    if entry.get("needs_server") != "frontend" or "playwright" not in " ".join(entry["cmd"]):
        return False
    cwd = Path(cfg["_root"]) / fmt(entry.get("cwd", "."), cfg)
    args = entry["cmd"]
    cfg_files = [cwd / args[args.index("--config") + 1]] if "--config" in args else list(cwd.glob("playwright.config.*"))
    return any(f.is_file() and "webServer" in f.read_text(encoding="utf-8", errors="replace") for f in cfg_files)


def run_entry(name, entry, cfg, caps, key, wt_env, dry=False) -> dict:
    missing = [r for r in entry.get("requires", []) if not caps.get(r)]
    if missing:
        return {"name": name, "status": "not_configured", "reason": f"tooling absent: {', '.join(missing)}"}
    if entry.get("needs_server") and not manages_own_server(entry, cfg):
        url = server_url(cfg, entry["needs_server"], wt_env)
        if not reachable(url):
            return {"name": name, "status": "blocked", "reason": f"{entry['needs_server']} not reachable at {url}"}
    raw_dir = docs_path(cfg, key) / ".raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    ext = "xml" if entry["format"] == "junit-xml" else "json"
    out = raw_dir / f"{name}.{ext}"
    if out.exists():
        out.unlink()
    extra = {"out": str(out)}
    cmd = fmt(entry["cmd"], cfg, **extra)
    cwd = Path(cfg["_root"]) / fmt(entry.get("cwd", "."), cfg)
    env = dict(os.environ)
    env.update(wt_env)
    env.update(fmt(entry.get("env", {}), cfg, **extra))
    if dry:
        return {"name": name, "status": "dry-run", "cmd": cmd, "cwd": str(cwd)}
    rc, stdout, stderr = run(cmd, cwd=cwd, env=env, timeout=entry.get("timeout", 1800))
    if not out.exists():
        tail = (stderr or stdout).strip().splitlines()[-5:]
        return {"name": name, "status": "blocked", "reason": f"no result file (exit {rc}): " + " | ".join(tail)}
    try:
        parsed = parse_file(out, entry["format"])
    except Exception as exc:  # malformed output is a failure to run, not a pass
        return {"name": name, "status": "blocked", "reason": f"unparseable result: {exc}"}
    return {"name": name, "status": "ran", "exit_code": rc, "raw": str(out.relative_to(cfg["_root"])),
            **{k: parsed[k] for k in ("total", "passed", "failed", "skipped")}, "tests": parsed["tests"]}


def run_tier(tier, key, cfg, dry=False) -> dict:
    root = cfg["_root"]
    caps = detect(root, cfg["frontend_dir"], cfg["backend_dir"])
    wt_env = load_worktree_env(root)
    entries = [(n, e) for n, e in cfg["tiers"].items() if e.get("tier") == tier]
    if not entries:
        return {"status": "not_configured", "reason": "no tier entries in config", "total": 0,
                "passed": 0, "failed": 0, "skipped": 0, "tests": [], "entries": []}
    results = [run_entry(n, e, cfg, caps, key, wt_env, dry) for n, e in entries]
    ran = [r for r in results if r["status"] == "ran"]
    blocked = [r for r in results if r["status"] == "blocked"]
    merged = merge([{"tests": r["tests"]} for r in ran]) if ran else {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "tests": []}
    if blocked:
        status, reason = "blocked", "; ".join(r["reason"] for r in blocked)
    elif ran:
        status, reason = "ran", ""
    else:
        status, reason = "not_configured", "; ".join(r.get("reason", "") for r in results)
    return {"status": status, "reason": reason, **merged,
            "entries": [{k: v for k, v in r.items() if k != "tests"} for r in results]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", required=True, choices=["unit", "api", "e2e"])
    ap.add_argument("--key", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ns = ap.parse_args(argv)
    cfg = load_config()
    res = run_tier(ns.tier, ns.key, cfg, ns.dry_run)
    if not ns.dry_run:
        path = docs_path(cfg, ns.key) / "tests-summary.json"
        summary = read_json(path, {}) or {}
        summary[ns.tier] = res
        write_json(path, summary)
    emit({k: v for k, v in res.items() if k != "tests"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
