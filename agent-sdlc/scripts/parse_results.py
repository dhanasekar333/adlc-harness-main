#!/usr/bin/env python3
"""Normalise test-runner output (Jest/Vitest JSON, Playwright JSON, JUnit XML).

Normalised shape: {"total","passed","failed","skipped","tests":[{"name","status"}]}
Usage: parse_results.py --format jest-json --file results.json
Counts come from the tool's own structured output, never from grepping console text.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit  # noqa: E402


def _summary(tests) -> dict:
    return {"total": len(tests),
            "passed": sum(t["status"] == "passed" for t in tests),
            "failed": sum(t["status"] == "failed" for t in tests),
            "skipped": sum(t["status"] == "skipped" for t in tests),
            "tests": tests}


def parse_jest_json(data: dict) -> dict:
    tests = []
    for suite in data.get("testResults", []):
        for a in suite.get("assertionResults", []):
            st = a.get("status", "")
            status = "passed" if st == "passed" else "failed" if st == "failed" else "skipped"
            tests.append({"name": a.get("fullName") or a.get("title", ""), "status": status})
        if not suite.get("assertionResults") and suite.get("status") == "failed":
            tests.append({"name": suite.get("name", "suite failed to run"), "status": "failed"})
    return _summary(tests)


def _walk_playwright(suite, trail, tests):
    title = suite.get("title", "")
    here = trail + ([title] if title and not title.endswith((".ts", ".js", ".tsx")) else [])
    for spec in suite.get("specs", []):
        name = " ".join(here + [spec.get("title", "")]).strip()
        for t in spec.get("tests", []):
            st = t.get("status", "")
            status = "failed" if st in ("unexpected",) else "skipped" if st == "skipped" else "passed"
            tests.append({"name": name, "status": status, "flaky": st == "flaky"})
    for child in suite.get("suites", []):
        _walk_playwright(child, here, tests)


def parse_playwright_json(data: dict) -> dict:
    tests: list = []
    for suite in data.get("suites", []):
        _walk_playwright(suite, [], tests)
    out = _summary(tests)
    out["flaky"] = sum(1 for t in tests if t.get("flaky"))
    return out


def parse_junit_xml(text: str) -> dict:
    root = ET.fromstring(text)
    tests = []
    for case in root.iter("testcase"):
        status = "passed"
        if case.find("failure") is not None or case.find("error") is not None:
            status = "failed"
        elif case.find("skipped") is not None:
            status = "skipped"
        tests.append({"name": case.get("name", ""), "status": status})
    return _summary(tests)


def parse_file(path, fmt) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    if fmt == "jest-json":
        return parse_jest_json(json.loads(text))
    if fmt == "playwright-json":
        return parse_playwright_json(json.loads(text))
    if fmt == "junit-xml":
        return parse_junit_xml(text)
    raise ValueError(f"unknown format {fmt}")


def merge(parts) -> dict:
    tests = [t for p in parts for t in p["tests"]]
    return _summary(tests)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", required=True, choices=["jest-json", "playwright-json", "junit-xml"])
    ap.add_argument("--file", required=True)
    ns = ap.parse_args(argv)
    emit(parse_file(ns.file, ns.format))
    return 0


if __name__ == "__main__":
    sys.exit(main())
