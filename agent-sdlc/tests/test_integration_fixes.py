"""Regression tests for bugs found while running the pipeline against a real fixture repo (docs/V2_TEST_LOG.md)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_scope, run_tier, sdlc_common, ticket_graph  # noqa: E402

TASKS = [{"id": "T-001", "files": ["frontend/src/faq.js"]}, {"id": "T-002", "files": ["backend/api/"]}]


class Scope(unittest.TestCase):
    def test_flags_files_outside_task_lists(self):
        r = check_scope.check(["frontend/src/faq.js", "frontend/src/new.js", "backend/api/x.py", "backend/main.py", "ctx.json"], TASKS)
        self.assertEqual(r["out_of_scope"], ["backend/main.py", "ctx.json"])
        self.assertFalse(r["ok"])

    def test_task_subset(self):
        r = check_scope.check(["backend/api/x.py"], TASKS, ["T-001"])
        self.assertEqual(r["out_of_scope"], ["backend/api/x.py"])


class Graph(unittest.TestCase):
    def test_dependent_base_uses_real_branch_name(self):
        r = ticket_graph.plan([{"key": "A-1", "branch": "feature/A-1-faq"}, {"key": "A-3", "depends_on": ["A-1"]}])
        self.assertEqual(r["bases"]["A-3"]["base"], "feature/A-1-faq")


class Ansi(unittest.TestCase):
    def test_run_strips_colour(self):
        rc, out, _ = sdlc_common.run([sys.executable, "-c", "print('\x1b[33mhi\x1b[39m')"])
        self.assertEqual(out.strip(), "hi")


class PlaywrightServer(unittest.TestCase):
    def test_webserver_config_means_tool_starts_server(self):
        with tempfile.TemporaryDirectory() as d:
            fe = Path(d) / "frontend" / "pt"
            fe.mkdir(parents=True)
            (fe / "playwright.config.ts").write_text("export default { webServer: { command: 'npm run dev' } }")
            cfg = sdlc_common.load_config(d)
            entry = {"cwd": "frontend", "cmd": ["npx", "playwright", "test", "--config", "pt/playwright.config.ts"], "needs_server": "frontend"}
            self.assertTrue(run_tier.manages_own_server(entry, cfg))
            (fe / "playwright.config.ts").write_text("export default {}")
            self.assertFalse(run_tier.manages_own_server(entry, cfg))
            self.assertFalse(run_tier.manages_own_server({**entry, "needs_server": "backend"}, cfg))


class StateInit(unittest.TestCase):
    def test_context_must_be_object(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d])
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "state.py"), "init", "--key", "K", "--mode", "chat",
                                "--context", "ctx.json"], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("--context must be", r.stderr)


if __name__ == "__main__":
    unittest.main()
