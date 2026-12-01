#!/usr/bin/env python3
"""Mechanical checks for the code-structure rules in references/frontend-structure.md and references/backend-structure.md.

Only rules that can be decided from the text of one file are here. Judgement calls (is this component in the right
layer, is this a duplicate) stay with the code-reviewer agent. Runs on the changed files only.
Violations fail the `structure` check, which feeds CHECKS_PASSED.

Usage: check_structure.py --key K     (reads the change set, writes nothing)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changed_files import changed  # noqa: E402
from sdlc_common import emit, load_config  # noqa: E402

FE_EXT = (".ts", ".tsx", ".js", ".jsx")
MAX_REPORTED = 50

# (rule id, regex, rule text, scope predicate on (rel_path, basename, text))
FRONTEND_RULES = [
    ("FE-LAYOUT-LOGIC", re.compile(r"\bcookies\(|\bredirect\(|NextResponse\.redirect|window\.location"),
     "layout files are structural: no cookie reads, redirects or auth logic (middleware only)",
     lambda rel, base, text: base.startswith("layout.")),
    ("FE-LAYOUT-CLIENT", re.compile(r"^\s*['\"]use client['\"]", re.M),
     "layout files stay static; only hoc/main-layout carries providers",
     lambda rel, base, text: base.startswith("layout.")),
    ("FE-HARDCODED-ROUTE", re.compile(r"""\b(href|push|replace|redirect)\s*[=(]\s*\{?\s*["'`]/[a-zA-Z]"""),
     "use route constants (PUBLIC_PATH, ROLE_A_PATH ...), never a path string in a component",
     lambda rel, base, text: "routes" not in rel and "constants" not in rel),
    ("FE-CONSOLE", re.compile(r"\bconsole\.log\("),
     "no console.log in source; use the Logger utility",
     lambda rel, base, text: True),
    ("FE-RELATIVE-IMPORT", re.compile(r"""from\s+["']\.\./\.\./"""),
     "use the @/ import alias instead of ../../ paths",
     lambda rel, base, text: True),
]

BACKEND_RULES = [
    ("BE-RAW-SQL", re.compile(r"""\bexecute\(\s*f?["']|\btext\(\s*f?["']"""),
     "no raw SQL strings: use the ORM or parameterised queries",
     lambda rel, base, text: True),
    ("BE-ENV", re.compile(r"\bos\.(getenv|environ)"),
     "read settings only through get_settings() (libs/common/config.py)",
     lambda rel, base, text: not rel.endswith("libs/common/config.py")),
    ("BE-ROUTER-DB", re.compile(r"\.query\(|\.execute\(|\.add\(|\.commit\("),
     "router.py is HTTP only; DB work goes in repository.py",
     lambda rel, base, text: base == "router.py" and "/routes/" in "/" + rel),
    ("BE-SERVICE-HTTP", re.compile(r"\bHTTPException\b|from fastapi"),
     "service.py is business logic only; HTTP concerns stay in router.py",
     lambda rel, base, text: base == "service.py"),
    ("BE-MODELS-ORM", re.compile(r"from libs\.db_management\.models|import libs\.db_management\.models"),
     "route models.py is Pydantic only; ORM models live in libs/db_management/models.py",
     lambda rel, base, text: base == "models.py" and "/routes/" in "/" + rel),
]

DEF_NO_RETURN = re.compile(r"^\s*def (?!__init__\b)\w+\(.*\)\s*:\s*$")


def _is_test(rel: str, base: str) -> bool:
    return "__tests__" in rel or "/tests/" in "/" + rel or base.startswith("test_") or re.search(r"\.(test|spec)\.", base)


def scan(root, files, frontend_dir="frontend", backend_dir="backend") -> dict:
    violations = []
    for f in files:
        rel = f.replace("\\", "/")
        base = rel.rsplit("/", 1)[-1]
        path = Path(root) / rel
        if not path.is_file() or _is_test(rel, base):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        rules = []
        if rel.startswith(frontend_dir.rstrip("/") + "/") and rel.endswith(FE_EXT):
            rules = FRONTEND_RULES
        elif rel.startswith(backend_dir.rstrip("/") + "/") and rel.endswith(".py"):
            rules = BACKEND_RULES
            if "/services/" in "/" + rel or "/libs/" in "/" + rel:
                for n, line in enumerate(text.splitlines(), 1):
                    if DEF_NO_RETURN.match(line):
                        violations.append({"file": rel, "line": n, "rule": "BE-TYPES",
                                           "text": line.strip()[:120],
                                           "why": "type hints on all function signatures (return type missing)"})
        for rule_id, rx, why, scope in rules:
            if not scope(rel, base, text):
                continue
            for m in rx.finditer(text):
                n = text.count("\n", 0, m.start()) + 1
                line = text.splitlines()[n - 1].strip()[:120]
                violations.append({"file": rel, "line": n, "rule": rule_id, "text": line, "why": why})
    return {"ok": not violations, "violations": violations[:MAX_REPORTED], "count": len(violations)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ns = ap.parse_args(argv)
    cfg = load_config()
    files = changed(cfg["_root"], cfg["base_branch"], False, cfg["docs_dir"])["files"]
    res = scan(cfg["_root"], files, cfg["frontend_dir"], cfg["backend_dir"])
    emit(res)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
