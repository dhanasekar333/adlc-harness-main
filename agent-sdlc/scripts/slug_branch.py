#!/usr/bin/env python3
"""One definition of slug and branch name for every mode.

Jira : feature/<KEY>-<slug>      Chat : feature/<slug>   (the slug is the key)
Usage: slug_branch.py --mode jira --key ICSCP-8 --title "FAQ page" [--check]
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import docs_path, emit, load_config, run  # noqa: E402


def slugify(title: str, max_words: int = 5, max_chars: int = 40) -> str:
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    words = [w for w in text.split("-") if w][:max_words]
    slug = "-".join(words)[:max_chars].strip("-")
    return slug or "task"


def branch_name(mode: str, key: str, title: str, cfg=None) -> str:
    s = (cfg or {}).get("slug", {})
    slug = slugify(title, s.get("max_words", 5), s.get("max_chars", 40))
    return f"feature/{key}-{slug}" if mode == "jira" else f"feature/{slug}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["jira", "chat"], required=True)
    ap.add_argument("--key", default="")
    ap.add_argument("--title", required=True)
    ap.add_argument("--check", action="store_true", help="report collisions")
    ns = ap.parse_args(argv)
    cfg = load_config()
    slug = slugify(ns.title, cfg["slug"]["max_words"], cfg["slug"]["max_chars"])
    key = ns.key if ns.mode == "jira" else slug
    if ns.mode == "jira" and not key:
        print("--key is required in jira mode", file=sys.stderr)
        return 2
    out = {"key": key, "slug": slug, "branch": branch_name(ns.mode, key, ns.title, cfg),
           "docs_dir": str(Path(cfg["docs_dir"]) / key)}
    if ns.check:
        rc, _, _ = run(["git", "rev-parse", "--verify", out["branch"]], cwd=cfg["_root"])
        out["collision"] = {"docs": docs_path(cfg, key).exists(), "branch": rc == 0}
    emit(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
