#!/usr/bin/env python3
"""Build the requirement -> AC -> test matrix from test names and structured results.

Recognised test-name styles: "[TC-001][AC-001] title" and "test_TC_001_AC_001_title".
Writes docs/<KEY>/traceability-summary.json and traceability-report.md.
Usage: build_traceability.py --key ICSCP-8
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import SIGNAL, docs_path, emit, load_config, norm_id, read_json, use_utf8_stdout, write_json  # noqa: E402
from state import load  # noqa: E402

TC_RE = re.compile(r"(?<![A-Za-z])TC[-_](\d+)", re.I)
AC_RE = re.compile(r"(?<![A-Za-z])AC[-_](\d+)", re.I)


def ids_in(name: str):
    return ({norm_id("TC", n) for n in TC_RE.findall(name)}, {norm_id("AC", n) for n in AC_RE.findall(name)})


def _num(value) -> str:
    m = re.search(r"(\d+)", str(value))
    return norm_id("AC", m.group(1)) if m else str(value)


def screenshot_acs(manifest) -> set:
    """ACs that have at least one screenshot in evidence/manifest.json (from evidence_copy.py)."""
    return {ac for entry in (manifest or []) for ac in entry.get("ac", [])}


def build(context: dict, tests_summary: dict, manifest=None) -> dict:
    acs = {_num(a["id"]): a for a in context.get("ACCEPTANCE_CRITERIA", [])}
    shots = screenshot_acs(manifest)
    tcs = {norm_id("TC", re.search(r"(\d+)", t["id"]).group(1)) for t in context.get("TEST_CASES", [])}
    seen_tcs, orphans, untagged, by_ac = set(), [], 0, {a: [] for a in acs}
    tiers = tests_summary or {}
    for tier, s in tiers.items():
        for t in s.get("tests", []):
            tc_ids, ac_ids = ids_in(t["name"])
            seen_tcs |= tc_ids
            if not tc_ids and not ac_ids:
                untagged += 1
                continue
            for ac in ac_ids:
                if ac in by_ac:
                    by_ac[ac].append({"name": t["name"], "tier": tier, "status": t["status"]})
                else:
                    orphans.append({"name": t["name"], "tier": tier, "ac": ac})
    none_ran = all(s.get("status") != "ran" for s in tiers.values()) if tiers else True
    rows, gaps = [], []
    for ac_id, ac in acs.items():
        ts = by_ac[ac_id]
        ran = [t for t in ts if t["status"] != "skipped"]
        if any(t["status"] == "failed" for t in ts):
            status, reason = "FAIL", "a linked test failed"
        elif not ran:
            status = "NOT_RUN"
            reason = "unverified_tier_skipped" if none_ran else "no_test"
        elif any(t["tier"] == "e2e" and t["status"] == "passed" for t in ts) and ac_id not in shots:
            # A UI criterion checked in a browser must show the screen it checked.
            status, reason = "NO_EVIDENCE", "e2e test passed but no screenshot linked to this AC"
        else:
            status, reason = "PASS", ""
        if status != "PASS":
            gaps.append({"ac": ac_id, "status": status, "reason": reason})
        rows.append({"id": ac_id, "text": ac.get("text", ""), "requirement": ac.get("requirement", ""),
                     "status": status, "reason": reason, "tests": ts})
    tc_missing = sorted(tcs - seen_tcs)
    overall = "FAILED" if any(r["status"] == "FAIL" for r in rows) else "GAPS" if gaps else "ALL_VERIFIED"
    return {"status": overall, "acs": rows, "gaps": gaps, "tc_missing": tc_missing,
            "orphans": orphans, "untagged_tests": untagged,
            "counts": {"acs": len(rows), "pass": sum(r["status"] == "PASS" for r in rows)}}


def render_md(key, title, res) -> str:
    icon = SIGNAL
    lines = [f"# Traceability Report: {key}", "", f"**Story:** {title}", "",
             f"**Overall:** {res['status']} ({res['counts']['pass']}/{res['counts']['acs']} criteria verified)", "",
             "| Requirement | Acceptance Criterion | Tests | Status |", "| --- | --- | --- | --- |"]
    for r in res["acs"]:
        tests = "<br>".join(f"{t['tier']}: {t['name']} ({t['status']})" for t in r["tests"]) or "none found"
        lines.append(f"| {r['requirement'] or '-'} | {r['id']} {r['text'][:80]} | {tests} | {icon[r['status']]} |")
    if res["tc_missing"]:
        lines += ["", "**Test cases from the ticket with no matching test:** " + ", ".join(res["tc_missing"])]
    if res["orphans"]:
        lines += ["", "**Tests linked to unknown criteria:** " + ", ".join(sorted({o['ac'] for o in res['orphans']}))]
    if res["untagged_tests"]:
        lines += ["", f"**Tests without TC/AC tags:** {res['untagged_tests']} (naming rule violated)"]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ns = ap.parse_args(argv)
    use_utf8_stdout()
    cfg = load_config()
    state = load(cfg, ns.key)
    d = docs_path(cfg, ns.key)
    res = build(state.get("context", {}), read_json(d / "tests-summary.json", {}),
                read_json(d / "evidence" / "manifest.json", []))
    write_json(d / "traceability-summary.json", res)
    (d / "traceability-report.md").write_text(render_md(ns.key, state.get("context", {}).get("STORY_TITLE", ""), res), encoding="utf-8")
    emit({"status": res["status"], "counts": res["counts"], "gaps": res["gaps"]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
