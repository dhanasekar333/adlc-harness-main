#!/usr/bin/env python3
"""Pattern-based secret scan over changed files (working tree, not git history).

Usage: secret_scan.py [--files a b c]   (default: changed_files)
Output JSON {status, findings:[{file,line,pattern,excerpt}]}. Excerpts are masked.
Findings are P0: never auto-fix; the key must be rotated by a human.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changed_files import changed  # noqa: E402
from sdlc_common import emit, load_config  # noqa: E402

PATTERNS = {
    "aws-access-key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "openai-style-key": re.compile(r"\bsk-[A-Za-z0-9]{20,}"),
    "github-token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}"),
    "supabase-token": re.compile(r"\bsbp_[a-f0-9]{40}"),
    "sendgrid-key": re.compile(r"\bSG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}"),
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "credential-literal": re.compile(
        r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token)\b\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"),
}
SKIP_SUFFIX = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".lock", ".woff", ".woff2", ".mp4")
SKIP_NAMES = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml")
SAFE_ENV_SUFFIX = (".example", ".sample", ".template", ".dist")


def mask(text: str) -> str:
    text = text.strip()
    return (text[:6] + "…[masked]") if len(text) > 8 else "[masked]"


def scan_text(text: str):
    for n, line in enumerate(text.splitlines(), 1):
        if "sdlc-allow-secret" in line:
            continue
        for name, rx in PATTERNS.items():
            m = rx.search(line)
            if m:
                yield n, name, mask(m.group(0))


def scan_files(root, files) -> dict:
    findings = []
    for rel in files:
        p = Path(root) / rel
        base = p.name.lower()
        if not p.is_file() or base.endswith(SKIP_SUFFIX) or base in SKIP_NAMES:
            continue
        if base.startswith(".env") and not base.endswith(SAFE_ENV_SUFFIX):
            findings.append({"file": rel, "line": 0, "pattern": "env-file-in-change-set", "excerpt": "[env file]"})
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for n, name, ex in scan_text(text):
            findings.append({"file": rel, "line": n, "pattern": name, "excerpt": ex})
    return {"status": "fail" if findings else "pass", "findings": findings, "files_scanned": len(files)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="*")
    ns = ap.parse_args(argv)
    cfg = load_config()
    files = ns.files if ns.files is not None else changed(cfg["_root"], cfg["base_branch"], True, cfg["docs_dir"])["files"]
    res = scan_files(cfg["_root"], files)
    emit(res)
    return 1 if res["findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
