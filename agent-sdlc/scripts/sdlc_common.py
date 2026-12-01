#!/usr/bin/env python3
"""Shared helpers for agent-sdlc v2 scripts. Python 3.9+, standard library only."""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

BUILTIN_CONFIG = {
    "base_branch": "main",
    "frontend_dir": "frontend",
    "backend_dir": "backend",
    "docs_dir": "docs",
    "jira": {"project_key": "", "atlassian_tool_prefix": "mcp__claude_ai_Atlassian__"},
    "ports": {"frontend": 3000, "backend": 8000},
    "slug": {"max_words": 5, "max_chars": 40},
    "gates": {"block_on_p1": False, "strict_modes": ["jira"]},
    "worktrees": {"dir_pattern": "../wt-{key}", "port_step": 10, "max_concurrency": 3,
                  "test_db_template": "app_test_{slug}", "install": []},
    "tiers": {},
    "checks": {},
}


class SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def plugin_root() -> Path:
    return Path(__file__).resolve().parent.parent


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def run(cmd, cwd=None, timeout=None, env=None):
    """Run a command (list). Returns (returncode, stdout, stderr). Never raises."""
    cmd = list(cmd)
    try:
        if not os.path.isabs(cmd[0]):
            found = shutil.which(cmd[0])
            if found:
                cmd[0] = found
        env = {**(os.environ if env is None else env), "NO_COLOR": "1"}  # no ANSI codes in captured output
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, ANSI.sub("", p.stdout), ANSI.sub("", p.stderr)
    except FileNotFoundError:
        return 127, "", f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout if isinstance(exc.stdout, str) else ""
        return 124, out, f"timeout after {timeout}s"


def repo_root(start=None) -> Path:
    cwd = Path(start) if start else Path.cwd()
    rc, out, _ = run(["git", "rev-parse", "--show-toplevel"], cwd=cwd)
    return Path(out.strip()) if rc == 0 and out.strip() else cwd


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(root=None) -> dict:
    """builtin <- plugin sdlc.config.json <- project sdlc.config.json (or $SDLC_CONFIG)."""
    root = Path(root) if root else repo_root()
    cfg = copy.deepcopy(BUILTIN_CONFIG)
    candidates = [plugin_root() / "sdlc.config.json"]
    candidates.append(Path(os.environ["SDLC_CONFIG"]) if os.environ.get("SDLC_CONFIG")
                      else root / "sdlc.config.json")
    for path in candidates:
        if path.is_file():
            cfg = deep_merge(cfg, json.loads(path.read_text(encoding="utf-8")))
    if os.environ.get("JIRA_PROJECT_KEY") and not cfg["jira"].get("project_key"):
        cfg["jira"]["project_key"] = os.environ["JIRA_PROJECT_KEY"]
    cfg["_root"] = str(root)
    return cfg


def fmt(value, cfg: dict, **extra):
    """Format {placeholders} in str / list / dict using config values."""
    ctx = SafeDict({
        "frontend_dir": cfg["frontend_dir"], "backend_dir": cfg["backend_dir"],
        "docs_dir": cfg["docs_dir"], "base_branch": cfg["base_branch"], **extra})
    if isinstance(value, str):
        return value.format_map(ctx)
    if isinstance(value, list):
        return [fmt(v, cfg, **extra) for v in value]
    if isinstance(value, dict):
        return {k: fmt(v, cfg, **extra) for k, v in value.items()}
    return value


def load_worktree_env(root) -> dict:
    """Read <root>/.sdlc/worktree.env (KEY=VALUE lines) written by worktree_setup."""
    path = Path(root) / ".sdlc" / "worktree.env"
    env = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def docs_path(cfg: dict, key: str) -> Path:
    return Path(cfg["_root"]) / cfg["docs_dir"] / key


def read_json(path, default=None):
    p = Path(path)
    if not p.is_file():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, p)


def norm_id(prefix: str, number) -> str:
    return f"{prefix.upper()}-{int(number):03d}"


# Status signals, same emoji family the v1 commands used (✅ pass, ❌ fail, ⚠️ not run, 🔴/🟡/🟢 severity).
SIGNAL = {"pass": "✅ PASS", "fail": "❌ FAIL", "skipped": "⚠️ SKIPPED", "na": "➖ N/A", "pending": "⏳ PENDING",
          "PASS": "✅ PASS", "FAIL": "❌ FAIL", "NOT_RUN": "⚠️ NOT RUN", "NO_EVIDENCE": "🟡 NO EVIDENCE"}
SEVERITY_ICON = {"P0": "🔴", "P1": "🔴", "P2": "🟡", "P3": "🟢"}
VERDICT_ICON = {"APPROVED": "✅", "CLEAR": "✅", "NEEDS_FIXES": "❌", "BLOCKED": "❌",
                "NEEDS REVIEW": "🟡", "UNVERIFIED": "⚠️"}


def use_utf8_stdout() -> None:
    """Windows consoles default to cp1252; the signals need UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def emit(obj) -> None:
    sys.stdout.write(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
