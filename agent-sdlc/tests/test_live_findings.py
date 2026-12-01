"""Regressions for defects found by the first headless live run (docs/V2_TEST_LOG.md, 'live run')."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import state  # noqa: E402
import verify_artifacts  # noqa: E402

GOOD = {"STORY_TITLE": "FAQ page with search",
        "ACCEPTANCE_CRITERIA": [{"id": "AC-001", "text": "GET /faq returns a list", "requirement": ""}]}


def cfg_for(root):
    return {"_root": str(root), "docs_dir": "docs", "frontend_dir": "frontend", "backend_dir": "backend",
            "base_branch": "main", "gates": {"block_on_p1": False, "strict_modes": ["jira"]}}


class ContextMustHaveCriteria(unittest.TestCase):
    """Live run: the context stage finished with an empty ACCEPTANCE_CRITERIA list, and nothing noticed."""

    def test_empty_context_is_refused(self):
        for ctx in ({}, {"STORY_TITLE": "t"}, {"STORY_TITLE": "t", "ACCEPTANCE_CRITERIA": []},
                    {"ACCEPTANCE_CRITERIA": [{"id": "AC-001", "text": "x"}]},
                    {"STORY_TITLE": "t", "ACCEPTANCE_CRITERIA": [{"id": "criterion one", "text": "x"}]},
                    {"STORY_TITLE": "t", "ACCEPTANCE_CRITERIA": [{"id": "AC-001", "text": ""}]}):
            self.assertTrue(state.context_errors({"context": ctx}), ctx)

    def test_good_context_is_accepted(self):
        self.assertEqual(state.context_errors({"context": GOOD}), [])

    def test_stage_done_is_refused_without_criteria(self):
        with tempfile.TemporaryDirectory() as d:
            data = state.new_state("K", "chat")
            sdef = state._stage_def(state.pipeline(), "context")
            errs = state.done_errors(data, sdef, cfg_for(d), {})
            self.assertTrue(any("context is incomplete" in e for e in errs), errs)
            data["context"] = GOOD
            self.assertEqual(state.done_errors(data, sdef, cfg_for(d), {}), [])

    def test_verify_artifacts_checks_the_content_too(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "state.json").write_text(json.dumps(state.new_state("K", "chat")), encoding="utf-8")
            self.assertTrue(verify_artifacts.content_errors("context", p))
            full = state.new_state("K", "chat")
            full["context"] = GOOD
            (p / "state.json").write_text(json.dumps(full), encoding="utf-8")
            self.assertEqual(verify_artifacts.content_errors("context", p), [])


class SkillText(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_context_skill_records_context_after_confirmation_from_a_file(self):
        text = self.read("skills/sdlc-context/SKILL.md")
        self.assertIn("docs/<KEY>/context.json", text)
        self.assertIn("--context @docs/<KEY>/context.json", text)
        self.assertIn("Do not run `state.py init` before this point", text)
        # regression: a link line had been inserted in the middle of a sentence
        self.assertNotIn("persona,\n   Shape of a complete ticket", text)

    def test_conductor_documents_the_bootstrap_order(self):
        text = self.read("commands/sdlc.md")
        self.assertIn("**Bootstrap:**", text)
        self.assertLess(text.index("**Bootstrap:**"), text.index("## 2. Single-ticket loop"))

    def test_no_questions_means_no_human_gate_turn(self):
        for rel in ("skills/sdlc-plan/SKILL.md", "commands/sdlc.md"):
            text = self.read(rel)
            self.assertIn("no questions asked", text, rel)
            self.assertIn("do not ask the user to confirm anything", text, rel)


if __name__ == "__main__":
    unittest.main()
