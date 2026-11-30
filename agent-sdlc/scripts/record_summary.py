#!/usr/bin/env python3
"""Validate and store a reviewer/auditor result that a read-only agent returned as JSON.

Read-only agents cannot write files; the orchestrator pipes their JSON here.
Kinds:
  review  -> review-summary.json   {verdict, findings[], fixes_applied?, fresh_review_after_fixes?}
  audit   -> merges into audits-summary.json  (--name security|a11y|design|hipaa) {verdict, findings[]}
  figma   -> figma-summary.json    {status, reason}
  docs    -> docs-summary.json     {status, url, reason}
Counts (blocking_open, p0, p1...) are derived here from findings; the agent's own counts are ignored.
Usage: echo '{...}' | record_summary.py --key K --kind review
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import docs_path, emit, load_config, read_json, write_json  # noqa: E402

SEV = {"P0", "P1", "P2", "P3"}
LEGACY = {"CRITICAL": "P0", "BLOCKER": "P0", "HIGH": "P1", "MAJOR": "P1", "MEDIUM": "P2", "LOW": "P3", "MINOR": "P3", "INFO": "P3"}


def clean_findings(raw) -> tuple:
    good, dropped = [], 0
    for f in raw or []:
        sev = LEGACY.get(str(f.get("severity", "")).upper(), str(f.get("severity", "")).upper())
        if sev not in SEV or not f.get("evidence"):
            dropped += 1  # findings without evidence are not accepted
            continue
        good.append({**f, "severity": sev})
    return good, dropped


def counts(findings) -> dict:
    return {f"p{i}": sum(f["severity"] == f"P{i}" for f in findings) for i in range(4)}


def record(kind, d: Path, data: dict, name="", block_p1=False) -> dict:
    findings, dropped = clean_findings(data.get("findings"))
    c = counts(findings)
    if kind == "review":
        blocking = c["p0"] + c["p1"]  # review blocks on P0 and P1
        verdict = data.get("verdict", "UNVERIFIED")
        if verdict == "APPROVED" and blocking:
            verdict = "NEEDS_FIXES"
        out = {"verdict": verdict, "findings": findings, "blocking_open": blocking, **c,
               "fixes_applied": bool(data.get("fixes_applied")),
               "fresh_review_after_fixes": bool(data.get("fresh_review_after_fixes")), "dropped_without_evidence": dropped}
        write_json(d / "review-summary.json", out)
        return out
    if kind == "audit":
        verdict = data.get("verdict", "NEEDS REVIEW")
        if c["p0"]:
            verdict = "BLOCKED"
        elif verdict == "CLEAR" and c["p1"] and block_p1:
            verdict = "NEEDS REVIEW"
        cur = read_json(d / "audits-summary.json", {"audits": {}})
        cur["audits"][name] = {"verdict": verdict, "findings": findings, **c, "dropped_without_evidence": dropped}
        write_json(d / "audits-summary.json", cur)
        return cur["audits"][name]
    if kind in ("figma", "docs"):
        out = {k: data.get(k, "") for k in ("status", "reason", "url")}
        write_json(d / f"{kind}-summary.json", out)
        return out
    raise SystemExit(f"unknown kind {kind}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--kind", required=True, choices=["review", "audit", "figma", "docs"])
    ap.add_argument("--name", default="")
    ns = ap.parse_args(argv)
    cfg = load_config()
    try:
        data = json.loads(sys.stdin.read())
    except ValueError as e:
        emit({"ok": False, "error": f"invalid JSON: {e}"})
        return 1
    out = record(ns.kind, docs_path(cfg, ns.key), data, ns.name, cfg["gates"]["block_on_p1"])
    emit({"ok": True, **{k: v for k, v in out.items() if k != "findings"}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
