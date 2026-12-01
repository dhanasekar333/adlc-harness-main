#!/usr/bin/env python3
"""Compute every gate flag from structured summaries. The model never decides a gate.

Flag status: pass | fail | pending | na (not applicable by scope) | skipped (tooling absent).
`skipped` satisfies a gate only in lenient modes (chat) or when waived in state.waivers.
Usage: gates.py --key ICSCP-8 [--stage pr] [--no-write] [--table]
Exit 1 when --stage pr and any required flag is unmet.
Rules: references/gate-matrix.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import SIGNAL, docs_path, emit, load_config, now_iso, plugin_root, read_json, use_utf8_stdout  # noqa: E402
from state import load, save  # noqa: E402


def F(status, reason=""):
    return {"status": status, "reason": reason}


def tier_flag(tier, summaries, facts) -> dict:
    for item in facts.get("tiers_not_applicable", []):
        name, why = (item, "") if isinstance(item, str) else (item.get("tier"), item.get("reason", ""))
        if name == tier:
            return F("na", why or "recorded as not applicable in plan")
    s = (summaries or {}).get(tier)
    if s is None:
        return F("pending", "tier not run")
    st = s.get("status")
    if st == "blocked":
        return F("fail", "blocked: " + s.get("reason", ""))
    if st == "not_configured":
        return F("skipped", s.get("reason", "tooling absent"))
    if s.get("total", 0) == 0:
        return F("fail", "no tests ran (zero tests never passes)")
    if s.get("failed", 0) or s.get("skipped", 0):
        return F("fail", f"{s.get('failed', 0)} failed, {s.get('skipped', 0)} skipped of {s['total']}")
    return F("pass", f"{s['passed']}/{s['total']} passed")


def checks_flags(summary) -> tuple:
    if summary is None:
        return F("pending", "checks not run"), F("pending", "build not run")
    checks = summary.get("checks", {})
    bad = [n for n, c in checks.items() if n != "build-frontend" and c["status"] in ("fail", "blocked")]
    skipped = [n for n, c in checks.items() if n != "build-frontend" and c["status"] == "skipped"]
    secrets = summary.get("secret_scan", {}).get("findings", [])
    if secrets:
        c = F("fail", f"{len(secrets)} secret finding(s): rotate and remove")
    elif bad:
        c = F("fail", "failing: " + ", ".join(bad))
    elif skipped:
        c = F("skipped", "tooling absent: " + ", ".join(skipped))
    else:
        c = F("pass")
    b = checks.get("build-frontend")
    if b is None:
        build = F("na", "no build check configured")
    elif b["status"] == "pass":
        build = F("pass")
    elif b["status"] == "na":
        build = F("na", b.get("reason", ""))
    elif b["status"] == "skipped":
        build = F("skipped", b.get("reason", ""))
    else:
        build = F("fail", b.get("reason") or b.get("tail", "")[:200])
    return c, build


def review_flag(s) -> dict:
    if s is None:
        return F("pending", "review not run")
    if s.get("verdict") != "APPROVED":
        return F("fail", f"verdict {s.get('verdict')}")
    if s.get("blocking_open", 0):
        return F("fail", f"{s['blocking_open']} blocking finding(s) open")
    if s.get("fixes_applied") and not s.get("fresh_review_after_fixes"):
        return F("fail", "fixes were applied but not re-reviewed")
    return F("pass")


def audits_flag(s, facts, block_p1) -> dict:
    if s is None:
        return F("pending", "audits not run")
    audits = s.get("audits", {})
    if facts.get("has_phi") and "hipaa" not in audits:
        return F("fail", "HIPAA audit required (has_phi) but missing")
    problems = []
    for name, a in audits.items():
        if a.get("p0") or a.get("verdict") == "BLOCKED":
            problems.append(f"{name}: P0/BLOCKED")
        elif a.get("verdict") in ("NEEDS_REVIEW", "NEEDS REVIEW"):
            problems.append(f"{name}: needs review")
        elif block_p1 and a.get("p1"):
            problems.append(f"{name}: open P1")
    return F("fail", "; ".join(problems)) if problems else F("pass")


def simple_flag(s, pending="not run") -> dict:
    if s is None:
        return F("pending", pending)
    st = s.get("status")
    return F(st if st in ("pass", "fail", "na", "skipped") else "fail", s.get("reason", ""))


def trace_flag(s, lenient) -> dict:
    if s is None:
        return F("pending", "traceability not built")
    if s["status"] == "ALL_VERIFIED":
        return F("pass")
    if s["status"] == "GAPS" and lenient and all(g.get("reason") == "unverified_tier_skipped" for g in s.get("gaps", [])):
        return F("skipped", "gaps only because test tooling is absent")
    detail = ", ".join(f"{g['ac']} {g['reason']}" for g in s.get("gaps", []))
    return F("fail", f"{s['status']}: {detail or str(len(s.get('gaps', []))) + ' gap(s)'}")


def compute(state, cfg) -> dict:
    d = docs_path(cfg, state["key"])
    facts = state.get("facts", {})
    lenient = state["mode"] not in cfg["gates"]["strict_modes"]
    tests = read_json(d / "tests-summary.json")
    checks, build = checks_flags(read_json(d / "checks-summary.json"))
    docs_s = read_json(d / "docs-summary.json")
    flags = {
        "CHECKS_PASSED": checks, "BUILD_PASSED": build,
        "CODE_REVIEW_PASSED": review_flag(read_json(d / "review-summary.json")),
        "UNIT_TESTS_PASSED": tier_flag("unit", tests, facts),
        "API_TESTS_PASSED": tier_flag("api", tests, facts),
        "E2E_PASSED": tier_flag("e2e", tests, facts),
        "TRACEABILITY_PASSED": trace_flag(read_json(d / "traceability-summary.json"), lenient),
        "AUDITS_PASSED": audits_flag(read_json(d / "audits-summary.json"), facts, cfg["gates"]["block_on_p1"]),
        "FIGMA_CHECK_PASSED": (F("na", "no Figma link") if not facts.get("has_figma", False)
                               else simple_flag(read_json(d / "figma-summary.json"))),
        "DOCS_PUBLISHED": (simple_flag(docs_s) if docs_s else
                           F("na", "no docs stage in chat mode") if state["mode"] == "chat" else F("pending", "docs not published")),
    }
    return flags


def satisfied(flag, name, state, lenient) -> bool:
    waived = any(w["flag"] == name for w in state.get("waivers", []))
    if flag["status"] in ("pass", "na"):
        return True
    return flag["status"] == "skipped" and (lenient or waived)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--stage", default="")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--table", action="store_true")
    ns = ap.parse_args(argv)
    cfg = load_config()
    state = load(cfg, ns.key)
    flags = compute(state, cfg)
    lenient = state["mode"] not in cfg["gates"]["strict_modes"]
    required = read_json(plugin_root() / "pipeline" / "pipeline.json")["pr_required_flags"]
    unmet = [n for n in required if not satisfied(flags[n], n, state, lenient)]
    if not ns.no_write:
        for name, f in flags.items():
            state["flags"][name] = {**f, "at": now_iso()}
        save(cfg, ns.key, state)
    if ns.table:
        use_utf8_stdout()
        for n, f in flags.items():
            ok = satisfied(f, n, state, lenient)
            sig = SIGNAL.get(f["status"], f["status"]).ljust(14)
            print(f"{'🟢' if ok else '🔴'} {n:<22} {sig} {f['reason']}".rstrip())
        print("✅ PR READY" if not unmet else "🔴 PR BLOCKED: " + ", ".join(unmet))
    else:
        emit({"flags": flags, "required": required, "unmet": unmet, "pr_ready": not unmet})
    return 1 if (ns.stage == "pr" and unmet) else 0


if __name__ == "__main__":
    sys.exit(main())
