"""Enforcement rules: requires, docs-only write scope, human gates, gates on stage done, and no orphan rule files."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import state  # noqa: E402


def cfg_for(root):
    return {"_root": str(root), "docs_dir": "docs", "frontend_dir": "frontend", "backend_dir": "backend",
            "base_branch": "main", "gates": {"block_on_p1": False, "strict_modes": ["jira"]}}


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True)


class Requires(unittest.TestCase):
    def setUp(self):
        self.pipe = state.pipeline()

    def test_every_requires_names_a_real_earlier_stage(self):
        order = [s["id"] for s in self.pipe["stages"]]
        for i, s in enumerate(self.pipe["stages"]):
            for r in s.get("requires", []):
                self.assertIn(r, order, f"{s['id']} requires unknown stage {r}")
                self.assertLess(order.index(r), i, f"{s['id']} requires a later stage {r}")

    def test_pr_gate_waits_for_every_check_stage(self):
        st = state.new_state("K", "chat")
        st["facts"] = {"has_figma": False}
        for sid in ("checks", "review", "tests", "traceability"):
            st["stages"][sid] = {"status": "done"}
        pr = state._stage_def(self.pipe, "pr_gate")
        self.assertEqual(state.unmet_requires(st, pr, self.pipe), ["audits"])

    def test_next_returns_missing_stage_instead_of_skipping_ahead(self):
        st = state.new_state("K", "chat")
        st["stages"]["context"] = {"status": "done"}
        st["facts"] = {"has_ui": True}
        self.assertEqual(state.next_stage(st, self.pipe)["stage"], "plan")

    def test_conditional_required_stage_is_not_required_when_skipped(self):
        st = state.new_state("K", "chat")
        st["facts"] = {"has_figma": False}
        pr = state._stage_def(self.pipe, "pr_gate")
        st["stages"].update({s: {"status": "done"} for s in ("checks", "review", "tests", "traceability", "audits")})
        self.assertEqual(state.unmet_requires(st, pr, self.pipe), [])


class DoneRules(unittest.TestCase):
    def setUp(self):
        self.pipe = state.pipeline()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = cfg_for(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_gate_stage_refused_until_gate_green(self):
        st = state.new_state("K", "jira")
        st["stages"]["implement"] = {"status": "done"}
        errs = state.done_errors(st, state._stage_def(self.pipe, "checks"), self.cfg, {})
        self.assertTrue(any("gate CHECKS_PASSED not satisfied" in e for e in errs), errs)

    def test_requires_error_is_reported(self):
        st = state.new_state("K", "jira")
        errs = state.done_errors(st, state._stage_def(self.pipe, "checks"), self.cfg, {})
        self.assertTrue(any(e.startswith("requires not done yet: implement") for e in errs), errs)

    def test_human_gate_needs_recorded_approval(self):
        st = state.new_state("K", "chat")
        st["stages"]["plan"] = {"status": "done"}
        decision = state._stage_def(self.pipe, "decision")
        errs = state.done_errors(st, decision, self.cfg, {})
        self.assertTrue(any("human gate 'plan-approval' not recorded" in e for e in errs), errs)
        st["approvals"] = {"plan-approval": {"note": "APPROVED", "at": "x"}}
        self.assertEqual(state.done_errors(st, decision, self.cfg, {}), [])

    def test_docs_only_stage_cannot_touch_source(self):
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.email", "a@b")
        git(self.root, "config", "user.name", "t")
        (self.root / "src").mkdir()
        (self.root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        git(self.root, "add", "src/a.py")
        git(self.root, "commit", "-qm", "base")
        (self.root / "docs" / "K").mkdir(parents=True)
        baseline = state._outside_docs(self.cfg)
        self.assertEqual(baseline, {})
        st = state.new_state("K", "chat")
        st["stages"]["context"] = {"status": "done"}
        st["stages"]["plan"] = {"status": "running"}
        st["approvals"] = {"clarifying-questions": {"note": "ok", "at": "x"}}
        plan = state._stage_def(self.pipe, "plan")
        prev = {"baseline": baseline}
        (self.root / "docs" / "K" / "plan.md").write_text("ok", encoding="utf-8")
        self.assertEqual(state.done_errors(st, plan, self.cfg, prev), [])  # writing docs is fine
        (self.root / "src" / "a.py").write_text("x = 2\n", encoding="utf-8")  # editing source is not
        errs = state.done_errors(st, plan, self.cfg, prev)
        self.assertTrue(any("outside docs/" in e and "src/a.py" in e for e in errs), errs)


class Links(unittest.TestCase):
    def test_every_reference_and_template_is_linked_from_a_real_file(self):
        """Orphan rule files are either linked from a skill, agent or script, or deleted."""
        # ARCHITECTURE.md lists every file, so it cannot count as a link. README and CLAUDE.md can.
        files = [p for pat in ("commands/*.md", "skills/sdlc-*/SKILL.md", "agents/*.md", "scripts/*.py",
                               "references/*.md", "templates/*", "pipeline/*.json")
                 for p in ROOT.glob(pat)]
        files += [ROOT / "README.md", ROOT.parent / "CLAUDE.md"]
        orphans = []
        for target in list((ROOT / "references").glob("*.md")) + list((ROOT / "templates").glob("*")):
            name = target.name
            linked = any(name in f.read_text(encoding="utf-8", errors="replace")
                         for f in files if f.resolve() != target.resolve())
            if not linked:
                orphans.append(name)
        self.assertEqual(orphans, [])


if __name__ == "__main__":
    unittest.main()
