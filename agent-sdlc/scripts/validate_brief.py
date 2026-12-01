#!/usr/bin/env python3
"""Deterministic checks for plan-decision-brief.html (self-contained, no placeholders).

Usage: validate_brief.py --file docs/K/plan-decision-brief.html [--acs AC-001,AC-002]
Checks: <title>, viewport meta, required section ids, no remote assets, no placeholder markers,
claim rows carry a valid data-status, every acceptance criterion id appears.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit  # noqa: E402

SECTIONS = ["decision", "problem", "plan", "tradeoffs", "evidence", "risks", "next"]
STATUSES = {"confirmed", "tested", "proposed", "inference", "assumption", "unknown"}
PLACEHOLDERS = ("TODO", "TBD", "FIXME", "PLACEHOLDER", "{{", "???", "lorem ipsum")
REMOTE = re.compile(r"""(?:src|href)\s*=\s*["'](?:https?:)?//""", re.I)


def validate(html: str, acs=()) -> dict:
    errors = []
    if not re.search(r"<title>\s*\S", html):
        errors.append("missing <title>")
    if 'name="viewport"' not in html:
        errors.append("missing viewport meta")
    for s in SECTIONS:
        if not re.search(rf'id=["\']{s}["\']', html):
            errors.append(f"missing section id={s}")
    if REMOTE.search(html) or re.search(r"url\(\s*['\"]?https?:", html):
        errors.append("remote asset found (brief must be self-contained)")
    low = html.lower()
    for p in PLACEHOLDERS:
        if p.lower() in low:
            errors.append(f"placeholder marker present: {p}")
    rows = re.findall(r'data-status=["\']([^"\']*)["\']', html)
    if not rows:
        errors.append("no claim rows with data-status")
    for r in rows:
        if r not in STATUSES:
            errors.append(f"invalid data-status '{r}'")
    plan_sec = re.search(r"<section[^>]*id=[\"']plan[\"'].*?</section>", html, re.S)
    if not plan_sec or not re.search(r'<svg[^>]*role="img"', plan_sec.group(0)) or 'data-node=' not in plan_sec.group(0):
        errors.append("plan section has no flow diagram (embed the SVG from diagram.py svg)")
    for ac in acs:
        digits = re.search(r"(\d+)", ac).group(1)
        if not re.search(rf"AC[-_]?0*{int(digits)}\b", html, re.I):
            errors.append(f"acceptance criterion {ac} not mentioned")
    return {"ok": not errors, "errors": errors, "claims": len(rows)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--acs", default="")
    ns = ap.parse_args(argv)
    p = Path(ns.file)
    if not p.is_file():
        emit({"ok": False, "errors": [f"{p} not found"]})
        return 1
    res = validate(p.read_text(encoding="utf-8"), [a for a in ns.acs.split(",") if a])
    emit(res)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
