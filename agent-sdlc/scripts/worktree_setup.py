#!/usr/bin/env python3
"""Create/remove/list git worktrees so parallel tickets never collide.

Each worktree gets unique ports and a test DB name, written to <wt>/.sdlc/worktree.env
(read by run_tier.py). Usage:
  worktree_setup.py create --key ICSCP-8 --branch feature/ICSCP-8-faq --base main --index 0 [--install]
  worktree_setup.py remove --key ICSCP-8 [--force]
  worktree_setup.py list
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit, fmt, load_config, run  # noqa: E402


def wt_path(cfg, key) -> Path:
    return (Path(cfg["_root"]) / fmt(cfg["worktrees"]["dir_pattern"], cfg, key=key)).resolve()


def env_for(cfg, key, index) -> dict:
    w = cfg["worktrees"]
    fe = cfg["ports"]["frontend"] + w["port_step"] * (index + 1)
    be = cfg["ports"]["backend"] + w["port_step"] * (index + 1)
    safe = "".join(c if c.isalnum() else "_" for c in key.lower())
    return {"PORT_FRONTEND": fe, "PORT_BACKEND": be, "BASE_URL": f"http://localhost:{fe}",
            "API_BASE_URL": f"http://localhost:{be}",
            "TEST_DATABASE_URL": fmt(w.get("test_db_template", ""), cfg, key=safe, slug=safe), "SDLC_KEY": key}


def create(cfg, key, branch, base, index, install) -> dict:
    root, path = cfg["_root"], wt_path(cfg, key)
    if path.exists():
        return {"ok": False, "error": f"worktree already exists: {path}"}
    exists = run(["git", "rev-parse", "--verify", branch], cwd=root)[0] == 0
    cmd = ["git", "worktree", "add", str(path), branch] if exists else ["git", "worktree", "add", "-b", branch, str(path), base]
    rc, out, err = run(cmd, cwd=root)
    if rc != 0:
        return {"ok": False, "error": err.strip() or out.strip()}
    (path / ".sdlc").mkdir(exist_ok=True)
    env = env_for(cfg, key, index)
    (path / ".sdlc" / "worktree.env").write_text("".join(f"{k}={v}\n" for k, v in env.items()), encoding="utf-8")
    gi = run(["git", "rev-parse", "--git-path", "info/exclude"], cwd=str(path))[1].strip()
    if gi:
        p = Path(gi) if Path(gi).is_absolute() else path / gi
        p.parent.mkdir(parents=True, exist_ok=True)
        existing = p.read_text(encoding="utf-8") if p.exists() else ""
        if ".sdlc/" not in existing:
            p.write_text(existing + "\n.sdlc/\n", encoding="utf-8")
    note = ""
    if install and cfg["worktrees"].get("install"):
        irc, _, ierr = run(cfg["worktrees"]["install"].split(), cwd=str(path / cfg["frontend_dir"]), timeout=600)
        note = "install ok" if irc == 0 else "install failed: " + ierr[-200:]
    return {"ok": True, "path": str(path), "branch": branch, "env": env, "note": note}


def remove(cfg, key, force) -> dict:
    cmd = ["git", "worktree", "remove", str(wt_path(cfg, key))] + (["--force"] if force else [])
    rc, _, err = run(cmd, cwd=cfg["_root"])
    return {"ok": rc == 0, "error": err.strip()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["create", "remove", "list"])
    ap.add_argument("--key", default="")
    ap.add_argument("--branch", default="")
    ap.add_argument("--base", default="")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--force", action="store_true")
    ns = ap.parse_args(argv)
    cfg = load_config()
    if ns.action == "list":
        emit({"ok": True, "worktrees": run(["git", "worktree", "list", "--porcelain"], cwd=cfg["_root"])[1]})
        return 0
    if not ns.key:
        emit({"ok": False, "error": "--key required"})
        return 1
    res = create(cfg, ns.key, ns.branch, ns.base or cfg["base_branch"], ns.index, ns.install) if ns.action == "create" else remove(cfg, ns.key, ns.force)
    emit(res)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
