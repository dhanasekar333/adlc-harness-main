#!/usr/bin/env python3
"""Turn the raw /sdlc argument string into a mode, an execution style and a ticket list.

Usage: resolve_mode.py --args "ICSCP-8" [--project-key ICSCP]
Prints JSON. See references/mode-matrix.md.
"""
from __future__ import annotations

import argparse
import re
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0] if "/" in __file__ else ".")
from sdlc_common import emit, load_config  # noqa: E402

KEY_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]{1,9})-(\d+)$")
KEY_SEARCH = re.compile(r"\b([A-Za-z][A-Za-z0-9]{1,9})-(\d+)\b")
FILLER = {"ticket", "tickets", "story", "stories", "and", "execute", "work", "on", "process",
          "implement", "run", "do", "the", "next", "issue", "issues", "number", "no", "#"}
KNOWN_FLAGS = {"--all", "--parallel", "--sequential", "--dry-run", "--resume",
               "--continue-on-fail", "--chat", "--local"}


def resolve(argline: str, project_key: str = "") -> dict:
    result = {"mode": None, "execution": None, "selection": None, "tickets": [],
              "description": "", "from_conversation": False, "notes": "",
              "needs_confirmation": False, "errors": [], "warnings": [],
              "flags": {"dry_run": False, "resume": False, "continue_on_fail": False}}
    flags, rest = set(), []
    for tok in argline.split():
        if tok.startswith("--"):
            if tok not in KNOWN_FLAGS:
                result["errors"].append(f"unknown flag {tok}")
            flags.add(tok)
        else:
            rest.append(tok)
    result["flags"].update(dry_run="--dry-run" in flags, resume="--resume" in flags,
                           continue_on_fail="--continue-on-fail" in flags)
    if "--parallel" in flags and "--sequential" in flags:
        result["errors"].append("--parallel and --sequential cannot be combined")
    text = " ".join(rest).strip()

    if flags & {"--chat", "--local"}:
        return _chat(result, text)

    # classify tokens
    keys, extra, bare = [], [], []
    for raw in rest:
        tok = raw.strip(",;")
        low = tok.lower()
        if not tok or low in FILLER:
            continue
        if KEY_RE.match(tok):
            keys.append(tok.upper())
        elif tok.isdigit() or (tok.startswith("#") and tok[1:].isdigit()):
            bare.append(tok.lstrip("#"))
        else:
            extra.append(raw)

    if not keys and not bare and extra:
        found = KEY_SEARCH.findall(text)
        if found and len(extra) <= 3:
            result["warnings"].append("a ticket key appears inside free text; confirm intent")
            result["needs_confirmation"] = True
        return _chat(result, text)

    if keys or bare:
        if bare and not project_key:
            result["errors"].append("bare ticket numbers need jira.project_key (or JIRA_PROJECT_KEY)")
        order = []  # keep the order the user typed
        for raw in rest:
            tok = raw.strip(",;").lstrip("#")
            if KEY_RE.match(tok):
                order.append(tok.upper())
            elif tok.isdigit() and project_key:
                order.append(f"{project_key.upper()}-{tok}")
        tickets = list(dict.fromkeys(order))
        if extra:
            result["notes"] = " ".join(extra)
            result["needs_confirmation"] = True
            result["warnings"].append("ticket key(s) plus extra text; confirm whether this is a Jira run")
        return _jira(result, tickets, "explicit", flags)

    # nothing but flags/filler
    if "--all" in flags:
        return _jira(result, [], "all", flags)
    if project_key:
        return _jira(result, [], "next", flags)
    return _chat(result, "")


def _jira(result, tickets, selection, flags):
    result["mode"], result["selection"], result["tickets"] = "jira", selection, tickets
    many = len(tickets) >= 2 or selection == "all"
    if "--parallel" in flags and many:
        result["execution"] = "parallel"
    elif many:
        result["execution"] = "sequential"
    elif selection == "next":
        result["execution"] = "single"
    else:
        result["execution"] = "single"
        if "--parallel" in flags:
            result["warnings"].append("--parallel ignored for a single ticket")
    return result


def _chat(result, text):
    result["mode"], result["execution"], result["selection"] = "chat", "chat", "description"
    result["description"] = text
    if not text:
        result["from_conversation"] = True
        result["selection"] = "conversation"
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--args", default="")
    ap.add_argument("--args-stdin", action="store_true", help="read the raw argument string from stdin (safe for quotes in free text)")
    ap.add_argument("--project-key", default=None)
    ns = ap.parse_args(argv)
    key = ns.project_key if ns.project_key is not None else load_config()["jira"].get("project_key", "")
    out = resolve(sys.stdin.read().strip() if ns.args_stdin else ns.args, key)
    emit(out)
    return 1 if out["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
