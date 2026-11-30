#!/usr/bin/env python3
"""Lint an ADF document (or markdown text) before it is posted to Jira.

Rejects: bare tokens that look like issue keys but are not the project key (AC-1, TC-2, FR-3),
bare URLs without a link mark, and missing required link hrefs (--require-link URL).
Usage: jira_lint.py --file comment.adf.json --project ICSCP [--require-link https://pr/1]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit  # noqa: E402

KEY_LIKE = re.compile(r"(?<![A-Za-z0-9])([A-Z][A-Z0-9]{1,9})-(\d+)(?![A-Za-z0-9])")
URL = re.compile(r"https?://[^\s)]+")


def walk(node, acc):
    if isinstance(node, dict):
        if node.get("type") == "text":
            links = [m["attrs"]["href"] for m in node.get("marks", []) if m.get("type") == "link"]
            acc.append((node.get("text", ""), links))
        for c in node.get("content", []) or []:
            walk(c, acc)
    elif isinstance(node, list):
        for c in node:
            walk(c, acc)


def lint(doc, project: str, required=()) -> dict:
    runs: list = []
    if isinstance(doc, str):
        runs = [(doc, [])]
    else:
        walk(doc, runs)
    errors, hrefs = [], set()
    for text, links in runs:
        hrefs.update(links)
        for m in KEY_LIKE.finditer(text):
            if m.group(1) != project:
                errors.append(f"bare token '{m.group(0)}' (Jira may auto-link it); use words like 'Criterion {int(m.group(2))}'")
        if URL.search(text) and not links:
            errors.append(f"bare URL without link mark: {URL.search(text).group(0)[:60]}")
    for r in required:
        if r not in hrefs:
            errors.append(f"required link missing: {r}")
    return {"ok": not errors, "errors": errors}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--require-link", action="append", default=[])
    ns = ap.parse_args(argv)
    raw = Path(ns.file).read_text(encoding="utf-8")
    try:
        doc = json.loads(raw)
    except ValueError:
        doc = raw
    res = lint(doc, ns.project, ns.require_link)
    emit(res)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
