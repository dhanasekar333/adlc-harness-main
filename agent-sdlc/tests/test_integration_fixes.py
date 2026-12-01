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


class DryRunAndResume(unittest.TestCase):
    def test_dry_run_modes_and_conditionals(self):
        import dry_run
        rows = {r["stage"]: r for r in dry_run.plan_for("K", "chat")}
        self.assertEqual(rows["docs"]["action"], "skip")
        self.assertEqual(rows["mockup"]["action"], "conditional")
        rows = {r["stage"]: r for r in dry_run.plan_for("K", "jira", {"facts": {"has_ui": False}, "stages": {"context": {"status": "done"}}})}
        self.assertEqual((rows["mockup"]["action"], rows["context"]["action"], rows["docs"]["action"]), ("skip", "done", "run"))

    def test_resume_returns_first_stage_not_done(self):
        import state
        st = state.new_state("K", "chat")
        for sid in ("context", "plan", "mockup", "decision", "branch", "tasks"):
            st["stages"][sid] = {"status": "done"}
        st["stages"]["implement"] = {"status": "running"}  # run killed midway
        st["facts"]["has_schema"] = False
        self.assertEqual(state.next_stage(st)["stage"], "implement")
        st["stages"]["implement"] = {"status": "done"}
        self.assertEqual(state.next_stage(st)["stage"], "checks")  # migrate skipped: no schema


class ReadOnlyAgents(unittest.TestCase):
    def test_reviewers_and_auditors_have_no_bash_or_write_tools(self):
        import re
        for name in ("code-reviewer", "spec-reviewer", "security-auditor", "a11y-auditor", "design-auditor", "hipaa-auditor"):
            fm = (ROOT / "agents" / f"{name}.md").read_text(encoding="utf-8").split("---")[1]
            tools = re.search(r"^tools:\s*(.*)$", fm, re.M).group(1)
            self.assertEqual(sorted(t.strip() for t in tools.split(",")), ["Glob", "Grep", "Read"], name)

    def test_make_diff_includes_untracked_and_uncommitted(self):
        import make_diff
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", *a], cwd=d, capture_output=True, check=True)
            git("init", "-q", "-b", "main"); git("config", "user.email", "a@b"); git("config", "user.name", "t")
            (Path(d) / "a.txt").write_text("one\n"); git("add", "a.txt"); git("commit", "-qm", "i")
            (Path(d) / "a.txt").write_text("two\n"); (Path(d) / "new.py").write_text("print(1)\n")
            body, files = make_diff.build(d, "main", "docs")
            self.assertIn("+two", body)
            self.assertIn("+print(1)", body)
            self.assertEqual(sorted(files), ["a.txt", "new.py"])


class Signals(unittest.TestCase):
    def test_e2e_acs_need_a_screenshot(self):
        import build_traceability as bt
        ctx = {"ACCEPTANCE_CRITERIA": [{"id": "AC-001", "text": "a"}, {"id": "AC-002", "text": "b"}],
               "TEST_CASES": []}
        tests = {"unit": {"status": "ran", "tests": [{"name": "[TC-001][AC-001] u", "status": "passed"}]},
                 "e2e": {"status": "ran", "tests": [{"name": "[TC-002][AC-002] e", "status": "passed"}]}}
        no_shot = bt.build(ctx, tests, [])
        self.assertEqual(no_shot["acs"][1]["status"], "NO_EVIDENCE")
        self.assertEqual(no_shot["acs"][0]["status"], "PASS")  # unit-only AC needs no screenshot
        self.assertEqual(no_shot["status"], "GAPS")
        with_shot = bt.build(ctx, tests, [{"file": "01.png", "ac": ["AC-002"]}])
        self.assertEqual(with_shot["status"], "ALL_VERIFIED")

    def test_render_uses_signals(self):
        import build_traceability as bt
        res = bt.build({"ACCEPTANCE_CRITERIA": [{"id": "AC-001", "text": "a"}]}, {}, [])
        md = bt.render_md("K", "t", res)
        self.assertIn("⚠️ NOT RUN", md)
