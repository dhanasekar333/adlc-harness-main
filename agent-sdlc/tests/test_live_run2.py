"""Regressions and notes from the second headless live run (docs/V2_TEST_LOG.md, 'live run')."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import changed_files  # noqa: E402


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True)


class RawOutputIsNeverPartOfAChangeSet(unittest.TestCase):
    def test_raw_files_are_excluded_even_without_a_gitignore(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            git(root, "init", "-q", "-b", "main")
            git(root, "config", "user.email", "a@b")
            git(root, "config", "user.name", "t")
            (root / "src").mkdir()
            (root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
            git(root, "add", "src/a.py")
            git(root, "commit", "-qm", "base")
            (root / "src" / "b.py").write_text("y = 2\n", encoding="utf-8")
            raw = root / "docs" / "K" / ".raw"
            raw.mkdir(parents=True)
            (raw / "change.diff").write_text("diff", encoding="utf-8")
            (root / "docs" / "K" / "plan.md").write_text("plan", encoding="utf-8")
            files = changed_files.changed(str(root), "main", True, "docs")["files"]
            self.assertIn("src/b.py", files)
            self.assertIn("docs/K/plan.md", files)  # normal docs are still included for the ship stage
            self.assertFalse([f for f in files if "/.raw/" in f], files)


class Guidance(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_stale_backend_is_documented_where_it_bites(self):
        self.assertIn("running the CURRENT code", self.read("skills/sdlc-test/SKILL.md"))
        self.assertIn("stale server answers 404", self.read("README.md"))

    def test_weak_assertions_are_called_out(self):
        text = self.read("references/test-conventions.md")
        self.assertIn("Assertions that can fail", text)
        self.assertIn("also passes when both calls return the same error", text)


if __name__ == "__main__":
    unittest.main()
