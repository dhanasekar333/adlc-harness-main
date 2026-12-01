#!/usr/bin/env python3
"""Render the PR description from state + summaries (no model needed).

Usage: pr_body.py --key ICSCP-8 > pr-body.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates  # noqa: E402
from sdlc_common import SIGNAL, docs_path, load_config, read_json  # noqa: E402
from state import load  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ns = ap.parse_args(argv)
    cfg = load_config()
    st = load(cfg, ns.key)
    d = docs_path(cfg, ns.key)
    flags = gates.compute(st, cfg)
    ctx = st.get("context", {})
    tr = read_json(d / "traceability-summary.json", {})
    out = [f"## {ns.key}: {ctx.get('STORY_TITLE', '')}", "", "### Acceptance criteria"]
    for a in tr.get("acs", []):
        out.append(f"- {SIGNAL.get(a['status'], a['status'])}: {a['id']} {a['text']}")
    out += ["", "### Gates", "| Gate | Status | Note |", "| --- | --- | --- |"]
    for n, f in flags.items():
        out.append(f"| {n} | {SIGNAL.get(f['status'], f['status'])} | {f['reason']} |")
    if st.get("waivers"):
        out += ["", "### Waivers"] + [f"- {w['flag']}: {w['reason']}" for w in st["waivers"]]
    out += ["", f"Evidence: `docs/{ns.key}/evidence/`  ·  Traceability: `docs/{ns.key}/traceability-report.md`"]
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
