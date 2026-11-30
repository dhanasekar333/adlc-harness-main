#!/usr/bin/env python3
"""Deterministic checks for self-contained stakeholder HTML artifacts."""

from __future__ import annotations

import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

MARKERS = ("TODO", "TBD", "FIXME", "PLACEHOLDER", "???")
INTERNAL_AUDIENCE_PHRASES = (
    "stakeholder confidence",
    "stakeholder overview",
    "proof stakeholders",
    "for stakeholders",
    "what this means for stakeholders",
)
REMOTE_SCHEMES = {"http", "https"}


class ArtifactParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.anchors: list[str] = []
        self.remote_assets: list[str] = []
        self.title_parts: list[str] = []
        self.in_title = False
        self.viewport = False
        self.standalone = False

    @staticmethod
    def _attrs(attrs: list[tuple[str, str | None]]) -> dict[str, str]:
        return {key.lower(): value or "" for key, value in attrs}

    @staticmethod
    def _is_remote(value: str) -> bool:
        if value.startswith("//"):
            return True
        return urlparse(value).scheme.lower() in REMOTE_SCHEMES

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        values = self._attrs(attrs)

        element_id = values.get("id", "").strip()
        if element_id:
            self.ids.append(element_id)

        if tag == "html" and values.get("data-artifact-mode", "").lower() in {
            "standalone",
            "self-contained",
        }:
            self.standalone = True

        if tag == "title":
            self.in_title = True

        if tag == "meta":
            if values.get("name", "").lower() == "viewport" and values.get("content", "").strip():
                self.viewport = True
            if values.get("name", "").lower() == "artifact-mode" and values.get("content", "").lower() in {
                "standalone",
                "self-contained",
            }:
                self.standalone = True

        href = values.get("href", "").strip()
        if tag == "a" and href.startswith("#") and len(href) > 1:
            self.anchors.append(unquote(href[1:]))

        candidates: list[str] = []
        if tag in {"script", "img", "audio", "video", "iframe", "source"}:
            candidates.extend(filter(None, (values.get("src", ""), values.get("srcset", ""))))
        if tag == "video" and values.get("poster", ""):
            candidates.append(values["poster"])
        if tag == "link" and "stylesheet" in values.get("rel", "").lower():
            candidates.append(href)

        for candidate in candidates:
            for value in (item.strip().split()[0] for item in candidate.split(",")):
                if value and self._is_remote(value):
                    self.remote_assets.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)


def validate(path: Path) -> list[str]:
    if not path.is_file():
        return [f"file not found: {path}"]

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return [f"cannot read UTF-8 HTML: {exc}"]

    parser = ArtifactParser()
    try:
        parser.feed(text)
        parser.close()
    except Exception as exc:  # HTMLParser subclasses may raise from handlers.
        return [f"HTML parse failure: {exc}"]

    errors: list[str] = []
    if not "".join(parser.title_parts).strip():
        errors.append("missing or empty title")
    if not parser.viewport:
        errors.append("missing viewport meta")

    for element_id, count in Counter(parser.ids).items():
        if count > 1:
            errors.append(f"duplicate id: {element_id}")

    known_ids = set(parser.ids)
    for anchor in dict.fromkeys(parser.anchors):
        if anchor not in known_ids:
            errors.append(f"unresolved anchor: #{anchor}")

    visible_text = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", text, flags=re.IGNORECASE | re.DOTALL)
    for marker in MARKERS:
        if marker in visible_text:
            errors.append(f"unresolved marker: {marker}")

    normalized_visible_text = " ".join(re.sub(r"<[^>]+>", " ", visible_text).split()).lower()
    for phrase in INTERNAL_AUDIENCE_PHRASES:
        if phrase in normalized_visible_text:
            errors.append(f"internal audience-management phrasing: {phrase}")

    if parser.standalone:
        for asset in dict.fromkeys(parser.remote_assets):
            errors.append(f"remote dependency in standalone artifact: {asset}")

    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: validate-artifact.py /absolute/path/to/artifact.html", file=sys.stderr)
        return 2

    path = Path(argv[1]).expanduser().resolve()
    errors = validate(path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print(f"PASS: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
