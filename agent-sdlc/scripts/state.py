#!/usr/bin/env python3
"""Per-ticket state file: docs/<KEY>/state.json. The single source of truth passed between stages.

Commands: init | get | set | stage | flag | fact | waive | next | show
Schema: references/state-schema.md
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import (docs_path, emit, load_config, now_iso, plugin_root,  # noqa: E402
                         read_json, write_json)

FLAG_STATUSES = {"pass", "fail", "pending", "na", "skipped"}
STAGE_STATUSES = {"pending", "running", "done", "failed", "skipped"}


def state_file(cfg, key) -> Path:
    return docs_path(cfg, key) / "state.json"


def new_state(key, mode, branch="", base="main", context=None) -> dict:
    return {"schema": 1, "key": key, "mode": mode, "branch": branch, "base_branch": base,
            "created": now_iso(), "updated": now_iso(), "context": context or {},
            "facts": {}, "stages": {}, "flags": {}, "waivers": [], "deviations": [], "decisions": []}


def load(cfg, key) -> dict:
    data = read_json(state_file(cfg, key))
    if data is None:
        raise SystemExit(f"no state for {key}: run `state.py init` first")
    return data


def save(cfg, key, data) -> None:
    data["updated"] = now_iso()
    write_json(state_file(cfg, key), data)


def pipeline(cfg=None):
    return read_json(plugin_root() / "pipeline" / "pipeline.json")


def _skip_reason(stage, facts) -> str:
    """Skip a conditional stage only when the planner recorded the fact as False."""
    rules = {"no_ui": ("has_ui", "no UI in scope"), "no_schema": ("has_schema", "no schema change"),
             "no_figma": ("has_figma", "no Figma link")}
    cond = stage.get("skip_if")
    if cond in rules:
        fact, reason = rules[cond]
        if fact in facts and not facts[fact]:
            return reason
    return ""


def next_stage(state, pipe=None) -> dict:
    """First stage not done/skipped for this mode. Auto-skips conditional stages."""
    pipe = pipe or pipeline()
    for stage in pipe["stages"]:
        if state["mode"] not in stage.get("modes", ["jira", "chat"]):
            continue
        cur = state["stages"].get(stage["id"], {}).get("status", "pending")
        if cur in ("done", "skipped"):
            continue
        reason = _skip_reason(stage, state.get("facts", {}))
        if reason:
            state["stages"][stage["id"]] = {"status": "skipped", "reason": reason, "at": now_iso()}
            continue
        return {"stage": stage["id"], "owner": stage["owner"], "phase": stage["phase"],
                "human_gate": stage.get("human_gate"), "status": cur}
    return {"stage": None, "owner": None, "phase": None, "human_gate": None, "status": "complete"}


def _parse_value(raw: str):
    if raw.startswith("@"):
        return json.loads(Path(raw[1:]).read_text(encoding="utf-8"))
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _set_path(obj, path, value):
    parts = path.split(".")
    for p in parts[:-1]:
        obj = obj.setdefault(p, {})
    obj[parts[-1]] = value


def _get_path(obj, path):
    for p in path.split("."):
        obj = obj[p] if isinstance(obj, dict) and p in obj else None
        if obj is None:
            break
    return obj


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "get", "set", "stage", "flag", "fact", "waive", "next", "show"):
        sp = sub.add_parser(name)
        sp.add_argument("--key", required=True)
        if name == "init":
            sp.add_argument("--mode", choices=["jira", "chat"], required=True)
            sp.add_argument("--branch", default="")
            sp.add_argument("--context", default="{}")
            sp.add_argument("--force", action="store_true")
        if name in ("get",):
            sp.add_argument("--path", default="")
        if name in ("set", "fact"):
            sp.add_argument("--path" if name == "set" else "--name", dest="path", required=True)
            sp.add_argument("--value", required=True)
        if name == "stage":
            sp.add_argument("--id", required=True)
            sp.add_argument("--status", choices=sorted(STAGE_STATUSES), required=True)
            sp.add_argument("--note", default="")
        if name == "flag":
            sp.add_argument("--name", required=True)
            sp.add_argument("--status", choices=sorted(FLAG_STATUSES), required=True)
            sp.add_argument("--reason", default="")
        if name == "waive":
            sp.add_argument("--flag", required=True)
            sp.add_argument("--reason", required=True)
    ns = ap.parse_args(argv)
    cfg = load_config()

    if ns.cmd == "init":
        path = state_file(cfg, ns.key)
        if path.exists() and not ns.force:
            print(f"state exists for {ns.key}; use --force to overwrite or `next` to resume",
                  file=sys.stderr)
            return 1
        context = _parse_value(ns.context)
        if not isinstance(context, dict):
            print("--context must be a JSON object or @path/to/file.json (got a plain string)", file=sys.stderr)
            return 1
        save(cfg, ns.key, new_state(ns.key, ns.mode, ns.branch, cfg["base_branch"], context))
        emit({"ok": True, "file": str(path)})
        return 0

    data = load(cfg, ns.key)
    if ns.cmd == "show":
        emit(data)
    elif ns.cmd == "get":
        emit(_get_path(data, ns.path) if ns.path else data)
    elif ns.cmd == "set":
        _set_path(data, ns.path, _parse_value(ns.value))
        save(cfg, ns.key, data)
        emit({"ok": True})
    elif ns.cmd == "fact":
        data.setdefault("facts", {})[ns.path] = _parse_value(ns.value)
        save(cfg, ns.key, data)
        emit({"ok": True})
    elif ns.cmd == "stage":
        rec = {"status": ns.status, "at": now_iso()}
        if ns.note:
            rec["note"] = ns.note
        data["stages"][ns.id] = rec
        save(cfg, ns.key, data)
        emit({"ok": True})
    elif ns.cmd == "flag":
        data["flags"][ns.name] = {"status": ns.status, "reason": ns.reason, "at": now_iso()}
        save(cfg, ns.key, data)
        emit({"ok": True})
    elif ns.cmd == "waive":
        data["waivers"].append({"flag": ns.flag, "reason": ns.reason, "at": now_iso()})
        save(cfg, ns.key, data)
        emit({"ok": True})
    elif ns.cmd == "next":
        out = next_stage(data)
        save(cfg, ns.key, data)
        emit(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
