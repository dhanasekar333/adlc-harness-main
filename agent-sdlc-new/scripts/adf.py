#!/usr/bin/env python3
"""Build Atlassian Document Format (ADF) JSON from simple markdown-ish text.

Supports: paragraphs, "- " bullets, "## " headings, [text](url) links (as real link marks),
bare URLs (auto-linked), **bold**, `code`. humanize_ids() turns AC-001 into "Criterion 1" so Jira
readers never see bare tokens that Jira auto-links as issue keys.
Usage: adf.py --in comment.md [--humanize] > comment.adf.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys

INLINE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)|(https?://[^\s)]+)|\*\*([^*]+)\*\*|`([^`]+)`")


def humanize_ids(text: str) -> str:
    text = re.sub(r"(?<![A-Za-z])AC[-_]0*(\d+)", r"Criterion \1", text)
    return re.sub(r"(?<![A-Za-z])TC[-_]0*(\d+)", r"Test case \1", text)


def inline(text: str) -> list:
    out, pos = [], 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            out.append({"type": "text", "text": text[pos:m.start()]})
        if m.group(1):
            out.append({"type": "text", "text": m.group(1), "marks": [{"type": "link", "attrs": {"href": m.group(2)}}]})
        elif m.group(3):
            out.append({"type": "text", "text": m.group(3), "marks": [{"type": "link", "attrs": {"href": m.group(3)}}]})
        elif m.group(4):
            out.append({"type": "text", "text": m.group(4), "marks": [{"type": "strong"}]})
        else:
            out.append({"type": "text", "text": m.group(5), "marks": [{"type": "code"}]})
        pos = m.end()
    if pos < len(text):
        out.append({"type": "text", "text": text[pos:]})
    return out or [{"type": "text", "text": " "}]


def to_adf(md: str, humanize: bool = False) -> dict:
    if humanize:
        md = humanize_ids(md)
    content, bullets = [], []

    def flush():
        nonlocal bullets
        if bullets:
            content.append({"type": "bulletList", "content": [
                {"type": "listItem", "content": [{"type": "paragraph", "content": inline(b)}]} for b in bullets]})
            bullets = []

    for line in md.splitlines():
        s = line.rstrip()
        if s.startswith(("- ", "* ")):
            bullets.append(s[2:])
            continue
        flush()
        if not s.strip():
            continue
        h = re.match(r"^(#{1,6})\s+(.*)$", s)
        if h:
            content.append({"type": "heading", "attrs": {"level": len(h.group(1))}, "content": inline(h.group(2))})
        else:
            content.append({"type": "paragraph", "content": inline(s)})
    flush()
    return {"version": 1, "type": "doc", "content": content or [{"type": "paragraph", "content": inline(" ")}]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="-")
    ap.add_argument("--humanize", action="store_true")
    ns = ap.parse_args(argv)
    text = sys.stdin.read() if ns.inp == "-" else open(ns.inp, encoding="utf-8").read()
    print(json.dumps(to_adf(text, ns.humanize), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
