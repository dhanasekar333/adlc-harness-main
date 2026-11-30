#!/usr/bin/env python3
"""Print the stage plan per ticket: owner, human gate, and which stages will be skipped and why. Changes nothing.

Usage: dry_run.py --mode jira|chat --keys ICSCP-8,ICSCP-9 [--text]
Uses docs/<KEY>/state.json when it exists (resume view: done stages, recorded facts); otherwise a fresh plan where
conditional stages show as "conditional" because their facts are only recorded after planning.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import docs_path, emit, load_config, read_json  # noqa: E402
from state import _skip_reason, pipeline  # noqa: E402

COND_TEXT = {"no_ui": "skipped if the plan has no UI", "no_schema": "skipped if there is no schema change",
             "no_figma": "skipped if there is no Figma link"}


def plan_for(key, mode, state=None) -> list:
    rows, state = [], state or {}
    facts, done = state.get("facts", {}), state.get("stages", {})
    for st in pipeline()["stages"]:
        row = {"stage": st["id"], "owner": st["owner"], "human_gate": st.get("human_gate") or "",
               "gates": st.get("gates", [])}
        if mode not in st.get("modes", ["jira", "chat"]):
            row.update(action="skip", why=f"not in {mode} mode")
        elif done.get(st["id"], {}).get("status") in ("done", "skipped"):
            row.update(action="done", why=done[st["id"]].get("reason", "already complete"))
        elif _skip_reason(st, facts):
            row.update(action="skip", why=_skip_reason(st, facts))
        elif st.get("skip_if"):
            row.update(action="conditional", why=COND_TEXT.get(st["skip_if"], st["skip_if"]) + " (decided after planning)")
        else:
            row.update(action="run", why="")
        rows.append(row)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["jira", "chat"], required=True)
    ap.add_argument("--keys", required=True)
    ap.add_argument("--text", action="store_true", help="human-readable table instead of JSON")
    ns = ap.parse_args(argv)
    cfg = load_config()
    out = {}
    for key in [k for k in ns.keys.split(",") if k]:
        out[key] = plan_for(key, ns.mode, read_json(docs_path(cfg, key) / "state.json"))
    if not ns.text:
        emit(out)
        return 0
    for key, rows in out.items():
        print(f"== {key} ({ns.mode})")
        for r in rows:
            extra = f"  [{r['why']}]" if r["why"] else ""
            gate = f"  human gate: {r['human_gate']}" if r["human_gate"] else ""
            print(f"  {r['action']:<11} {r['stage']:<13} {r['owner']}{gate}{extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
