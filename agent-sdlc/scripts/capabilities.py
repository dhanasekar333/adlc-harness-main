#!/usr/bin/env python3
"""Detect which tooling exists in the project (read-only filesystem probes).

Output JSON capability map used by run_checks, run_tier and gates.
Usage: capabilities.py [--root PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import emit, load_config  # noqa: E402

ESLINT_FILES = [".eslintrc", ".eslintrc.js", ".eslintrc.cjs", ".eslintrc.json", ".eslintrc.yml",
                "eslint.config.js", "eslint.config.mjs", "eslint.config.cjs", "eslint.config.ts"]
PRETTIER_FILES = [".prettierrc", ".prettierrc.json", ".prettierrc.js", "prettier.config.js", ".prettierrc.yml"]


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _any_exists(base: Path, names) -> bool:
    return any((base / n).exists() for n in names)


def detect(root, frontend_dir="frontend", backend_dir="backend") -> dict:
    root = Path(root)
    fe = root / frontend_dir
    if not fe.is_dir() and (root / "package.json").is_file():
        fe = root
    be = root / backend_dir
    pkg_raw = _read(fe / "package.json")
    try:
        pkg = json.loads(pkg_raw) if pkg_raw else {}
    except json.JSONDecodeError:
        pkg = {}
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    scripts = pkg.get("scripts", {})
    pyproject = _read(be / "pyproject.toml") + _read(be / "requirements.txt") + _read(be / "setup.cfg")
    has_py = be.is_dir() and (any((be / n).exists() for n in ("pyproject.toml", "requirements.txt", "setup.cfg"))
                              or any(be.glob("*.py")))
    return {
        "has_frontend": (fe / "package.json").is_file(),
        "has_backend": has_py,
        "node_modules": (fe / "node_modules").is_dir(),
        "eslint": "eslint" in deps or _any_exists(fe, ESLINT_FILES),
        "tsc": (fe / "tsconfig.json").is_file(),
        "prettier": "prettier" in deps or _any_exists(fe, PRETTIER_FILES),
        "build": "build" in scripts,
        "js_unit": "vitest" in deps or "jest" in deps,
        "playwright": "@playwright/test" in deps or any(fe.glob("**/playwright.config.*")) if fe.is_dir() else False,
        "api_tests": (fe / "api_tests").is_dir(),
        "ruff": "ruff" in pyproject,
        "mypy": "mypy" in pyproject,
        "pytest": "pytest" in pyproject or (be / "tests").is_dir(),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None)
    ns = ap.parse_args(argv)
    cfg = load_config(ns.root)
    emit(detect(cfg["_root"], cfg["frontend_dir"], cfg["backend_dir"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
