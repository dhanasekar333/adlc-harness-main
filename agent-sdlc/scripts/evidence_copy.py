#!/usr/bin/env python3
"""Copy ticket-relevant Playwright screenshots into docs/<KEY>/evidence/ with a manifest.

Reads the Playwright JSON report (attachments carry real file paths), so it does not depend on
Playwright's folder-name slugs. Keeps tests tagged with TC/AC ids, drops skipped tests, takes the
last image per test, numbers files in order.
Usage: evidence_copy.py --key ICSCP-8 [--report path/to/e2e.json]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_traceability import ids_in  # noqa: E402
from sdlc_common import docs_path, emit, load_config, write_json  # noqa: E402


def collect(suite, trail, out):
    title = suite.get("title", "")
    here = trail + ([title] if title and not title.endswith((".ts", ".js", ".tsx")) else [])
    for spec in suite.get("specs", []):
        name = " ".join(here + [spec.get("title", "")]).strip()
        for t in spec.get("tests", []):
            images = [a["path"] for r in t.get("results", []) for a in r.get("attachments", [])
                      if str(a.get("contentType", "")).startswith("image/") and a.get("path")]
            out.append({"name": name, "status": t.get("status", ""), "images": images})
    for child in suite.get("suites", []):
        collect(child, here, out)


def select(report: dict) -> list:
    items: list = []
    for s in report.get("suites", []):
        collect(s, [], items)
    keep = []
    for it in items:
        tcs, acs = ids_in(it["name"])
        if (tcs or acs) and it["status"] != "skipped" and it["images"]:
            keep.append({**it, "image": it["images"][-1], "tc": sorted(tcs), "ac": sorted(acs)})
    return keep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--report", default="")
    ns = ap.parse_args(argv)
    cfg = load_config()
    d = docs_path(cfg, ns.key)
    report_path = Path(ns.report) if ns.report else d / ".raw" / "e2e.json"
    if not report_path.is_file():
        emit({"ok": False, "copied": 0, "reason": f"report not found: {report_path}"})
        return 1
    report = json.loads(report_path.read_text(encoding="utf-8"))
    ev = d / "evidence"
    if ev.exists():
        for f in ev.glob("*"):
            if f.is_file():
                f.unlink()
    ev.mkdir(parents=True, exist_ok=True)
    manifest = []
    for i, it in enumerate(select(report), 1):
        src = Path(it["image"])
        if not src.is_absolute():
            src = Path(cfg["_root"]) / cfg["frontend_dir"] / src
        if not src.is_file():
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", it["name"].lower()).strip("-")[:60]
        dest = ev / f"{i:02d}-{slug}.png"
        shutil.copy2(src, dest)
        manifest.append({"file": dest.name, "test": it["name"], "tc": it["tc"], "ac": it["ac"], "status": it["status"]})
    write_json(ev / "manifest.json", manifest)
    emit({"ok": bool(manifest), "copied": len(manifest), "dir": str(ev.relative_to(cfg["_root"]))})
    return 0 if manifest else 1


if __name__ == "__main__":
    sys.exit(main())
