"""The state and summary files are written only by the pipeline scripts (hooks/guard_state.py)."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hooks"))

import guard_state  # noqa: E402


class Paths(unittest.TestCase):
    def test_pipeline_files_are_blocked(self):
        for bad in ["docs/K/state.json", "docs/ICSCP-8/tests-summary.json", "docs\\K\\checks-summary.json",
                    "C:/repo/docs/K/review-summary.json", "docs/K/.raw/change.diff", "docs/K/.raw/e2e.json",
                    "docs/K/evidence/manifest.json", "docs/K/traceability-summary.json"]:
            self.assertIsNotNone(guard_state.check_path(bad), bad)

    def test_normal_docs_are_allowed(self):
        for ok in ["docs/K/plan.md", "docs/K/tasks.md", "docs/K/mockup.html", "docs/K/plan-decision-brief.html",
                   "docs/K/security-report.md", "docs/K/implementation-report.md", "docs/K/pr-body.md",
                   "docs/K/evidence/01-test.png", "frontend/src/summary.json", "docs/state.json.md",
                   "src/state.json", "docs/K/plan-diagram.svg"]:
            self.assertIsNone(guard_state.check_path(ok), ok)


class Commands(unittest.TestCase):
    def test_shell_writes_are_blocked(self):
        for bad in ["echo '{}' > docs/K/state.json", "echo x >> docs/K/tests-summary.json",
                    "cat a | tee docs/K/review-summary.json", "sed -i 's/fail/pass/' docs/K/checks-summary.json",
                    "cp /tmp/x.json docs/K/audits-summary.json", "mv x docs/K/state.json",
                    "echo y > docs/K/.raw/change.diff"]:
            self.assertIsNotNone(guard_state.check_command(bad), bad)

    def test_reads_and_script_calls_are_allowed(self):
        for ok in ["cat docs/K/state.json", "python scripts/state.py show --key K",
                   "python scripts/state.py stage --key K --id plan --status done",
                   "echo '{}' | python scripts/record_summary.py --key K --kind review",
                   "python scripts/run_tier.py --tier unit --key K > /dev/null",
                   "python scripts/pr_body.py --key K > docs/K/pr-body.md",
                   "git add docs/K/state.json", "git diff -- docs/K/tests-summary.json", "ls docs/K/.raw"]:
            self.assertIsNone(guard_state.check_command(ok), ok)


class Process(unittest.TestCase):
    def run_hook(self, tool_input):
        return subprocess.run([sys.executable, str(ROOT / "hooks" / "guard_state.py")],
                              input=json.dumps({"tool_input": tool_input}), text=True, capture_output=True)

    def test_exit_code_2_with_message(self):
        p = self.run_hook({"file_path": "docs/K/state.json", "content": "{}"})
        self.assertEqual(p.returncode, 2)
        self.assertIn("pipeline file", p.stderr)
        p = self.run_hook({"command": "echo {} > docs/K/state.json"})
        self.assertEqual(p.returncode, 2)

    def test_allowed_paths_exit_zero(self):
        self.assertEqual(self.run_hook({"file_path": "docs/K/plan.md"}).returncode, 0)
        self.assertEqual(self.run_hook({"command": "python scripts/state.py show --key K"}).returncode, 0)


class Wiring(unittest.TestCase):
    def test_registered_for_write_edit_and_bash(self):
        cfg = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        for matcher in ("Write|Edit|MultiEdit", "Bash"):
            entry = next(e for e in cfg["hooks"]["PreToolUse"] if e["matcher"] == matcher)
            self.assertTrue(any("guard_state.py" in h["command"] for h in entry["hooks"]), matcher)


if __name__ == "__main__":
    unittest.main()
