#!/usr/bin/env python3
"""Validate tasks.md and compute parallel waves.

Task line:  - [ ] T-001 [P] (depends: T-000, T-002) Title
Sub-lines:  - Files: a, b      - Covers: AC-001, AC-002      - Acceptance: ...
Checks: unique ids, known dependencies, no cycles, every task has Files/Covers/Acceptance,
every acceptance criterion in state.context is covered by >= 1 task.
Usage: check_tasks.py --key ICSCP-8 [--acs AC-001,AC-002]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_traceability import _num  # noqa: E402
from sdlc_common import docs_path, emit, load_config, norm_id  # noqa: E402
from state import load  # noqa: E402

TASK_RE = re.compile(r"^-\s*\[( |x|X)\]\s*(T-\d+)\s*(\[P\])?\s*(?:\(depends:\s*([^)]*)\))?\s*(.*)$")
FIELD_RE = re.compile(r"^\s+-\s*(Files|Covers|Acceptance)\s*:\s*(.*)$", re.I)


def parse(text: str) -> list:
    tasks, cur = [], None
    for line in text.splitlines():
        m = TASK_RE.match(line)
        if m:
            cur = {"id": m.group(2), "done": m.group(1).lower() == "x", "parallel": bool(m.group(3)),
                   "depends": [d.strip() for d in (m.group(4) or "").split(",") if d.strip()],
                   "title": m.group(5).strip(), "files": [], "covers": [], "acceptance": ""}
            tasks.append(cur)
            continue
        f = FIELD_RE.match(line)
        if f and cur:
            kind, val = f.group(1).lower(), f.group(2).strip()
            if kind == "files":
                cur["files"] = [x.strip() for x in val.split(",") if x.strip()]
            elif kind == "covers":
                cur["covers"] = [_num(x) for x in re.findall(r"AC[-_]?\d+", val, re.I)]
            else:
                cur["acceptance"] = val
    return tasks


def waves(tasks) -> tuple:
    remaining = {t["id"]: set(t["depends"]) for t in tasks}
    out, done = [], set()
    while remaining:
        ready = sorted(i for i, deps in remaining.items() if deps <= done)
        if not ready:
            return out, sorted(remaining)
        out.append(ready)
        done |= set(ready)
        for i in ready:
            del remaining[i]
    return out, []


def validate(tasks, acs) -> dict:
    errors, ids = [], [t["id"] for t in tasks]
    if not tasks:
        errors.append("no tasks found (expected '- [ ] T-001 ...' lines)")
    for dup in {i for i in ids if ids.count(i) > 1}:
        errors.append(f"duplicate task id {dup}")
    for t in tasks:
        for dep in t["depends"]:
            if dep not in ids:
                errors.append(f"{t['id']} depends on unknown {dep}")
        for field in ("files", "covers", "acceptance"):
            if not t[field]:
                errors.append(f"{t['id']} missing {field.capitalize()}")
    wv, cyc = waves(tasks)
    if cyc:
        errors.append("dependency cycle among: " + ", ".join(cyc))
    covered = {a for t in tasks for a in t["covers"]}
    uncovered = sorted(set(acs) - covered)
    if uncovered:
        errors.append("acceptance criteria not covered by any task: " + ", ".join(uncovered))
    return {"ok": not errors, "errors": errors, "tasks": len(tasks), "waves": wv, "uncovered_acs": uncovered}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--acs", default="")
    ns = ap.parse_args(argv)
    cfg = load_config()
    path = docs_path(cfg, ns.key) / "tasks.md"
    if not path.is_file():
        emit({"ok": False, "errors": [f"{path} not found"]})
        return 1
    if ns.acs:
        acs = [_num(a) for a in ns.acs.split(",")]
    else:
        acs = [_num(a["id"]) for a in load(cfg, ns.key).get("context", {}).get("ACCEPTANCE_CRITERIA", [])]
    res = validate(parse(path.read_text(encoding="utf-8")), acs)
    emit(res)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
