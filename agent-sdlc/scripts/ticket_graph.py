#!/usr/bin/env python3
"""Plan parallel execution of several tickets from their dependencies.

Input JSON: {"tickets": [{"key": "A-1", "branch": "feature/A-1-faq", "depends_on": ["A-2"]}, ...]}  (file or stdin)
`branch` is the real branch name from slug_branch.py / state.json; without it a dependent ticket's base is guessed as feature/<KEY>.
Output: waves (Kahn), cycle report, per-ticket base branch (first dependency's branch; extra
dependencies listed in merge_from), and concurrency-limited batches.
Usage: ticket_graph.py --in tickets.json [--max-concurrency 3] [--base main]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit  # noqa: E402


def plan(tickets: list, max_conc: int = 3, base: str = "main", branch_of=None) -> dict:
    named = {t["key"]: t["branch"] for t in tickets if t.get("branch")}
    branch_of = branch_of or (lambda k: named.get(k, f"feature/{k}"))
    keys = [t["key"] for t in tickets]
    deps = {t["key"]: [d for d in t.get("depends_on", []) if d in keys] for t in tickets}
    external = {t["key"]: [d for d in t.get("depends_on", []) if d not in keys] for t in tickets}
    remaining, done, waves = {k: set(v) for k, v in deps.items()}, set(), []
    while remaining:
        ready = sorted(k for k, d in remaining.items() if d <= done)
        if not ready:
            return {"ok": False, "cycle": sorted(remaining), "waves": waves}
        waves.append(ready)
        done |= set(ready)
        for k in ready:
            del remaining[k]
    batches = [[w[i:i + max_conc] for i in range(0, len(w), max_conc)] for w in waves]
    bases = {}
    for k in keys:
        d = deps[k]
        bases[k] = {"base": branch_of(d[0]) if d else base, "merge_from": [branch_of(x) for x in d[1:]]}
    return {"ok": True, "waves": waves, "batches": batches, "bases": bases, "external_deps": external}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="-")
    ap.add_argument("--max-concurrency", type=int, default=3)
    ap.add_argument("--base", default="main")
    ns = ap.parse_args(argv)
    data = json.loads(sys.stdin.read() if ns.inp == "-" else open(ns.inp, encoding="utf-8").read())
    res = plan(data["tickets"], ns.max_concurrency, ns.base)
    emit(res)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
