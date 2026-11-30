"""Every `script.py [subcommand] --flag ...` snippet in the v2 markdown must use a real script and real flags."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = {p.name: p for p in (ROOT / "scripts").glob("*.py")}
DOCS = [ROOT / "commands" / "sdlc.md", ROOT / "MANIFEST.md"] + \
    list((ROOT / "skills").glob("sdlc-*/SKILL.md")) + list((ROOT / "agents").glob("*.md")) + \
    list((ROOT / "references").glob("*.md")) + list((ROOT / "templates").glob("*.md"))
SNIPPET = re.compile(r"(?<![\w-])(\w+)\.py((?:\s+[^\s`|;&)]+)*)")
_cache = {}


def help_text(script, sub=None):
    k = (script, sub)
    if k not in _cache:
        cmd = [sys.executable, str(SCRIPTS[script])] + ([sub] if sub else []) + ["--help"]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        _cache[k] = (r.returncode, r.stdout + r.stderr)
    return _cache[k]


class DocsCli(unittest.TestCase):
    def test_snippets(self):
        problems, checked = [], 0
        for f in DOCS:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                for m in SNIPPET.finditer(line):
                    name = m.group(1) + ".py"
                    if name not in SCRIPTS:
                        continue  # other files (test_sdlc.py, hook scripts, v1 skill scripts)
                    tokens = m.group(2).split()
                    top = help_text(name)[1]
                    sub = None
                    choices = re.search(r"\{([\w,-]+)\}", top)
                    if choices and tokens and tokens[0] in choices.group(1).split(","):
                        sub = tokens[0]
                    text = help_text(name, sub)[1]
                    checked += 1
                    for fl in set(re.findall(r"(?<![\w-])(--[a-z][\w-]*)", " ".join(tokens))):
                        if fl not in text:
                            problems.append(f"{f.relative_to(ROOT)}:{n}: {name} {sub or ''} has no flag {fl}")
        self.assertGreater(checked, 20)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
