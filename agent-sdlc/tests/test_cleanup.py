"""The v1 cleanup stays done: removed things stay removed, nothing points at them, and no third-party plugin is referenced."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # agent-sdlc/
REPO = ROOT.parent

REMOVED_SKILLS = [
    "brainstorm", "create-tasks", "implement-code", "code-review", "parallel-checks", "parallel-audits", "parallel-tests",
    "parallel-docs", "parallel-multi-ticket", "plan-diagram", "ui-mockup", "creating-stakeholder-decision-artifacts",
    "jira-context", "chat-context", "traceability", "unit-tests", "e2e-tests", "api-tests", "backend-tests",
    "playwright-tests", "security-check", "hipaa-check", "desgin-audit", "component-architecture", "layout-architecture",
]
KEPT_SKILLS = ["commit", "pr-review", "handoff", "gcp-deploy", "vercel-deploy", "pytest-unit-tests", "nextjs-template",
               "python-template", "figma-ui-check", "supabase-migrations", "confluence"]

# names are split so this file never matches its own scan
THIRD_PARTY = ["super" + "powers", "impec" + "cable", "pony" + "tail", "ui-ux-" + "pro-max", "artifact-" + "design",
               "lav" + "ish", "spec" + "kit"]
# unambiguous names of removed v1 commands and skills (plan-diagram is also a v2 artifact name, so it is not listed)
REMOVED_NAMES = ["jira-story-executor", "story-executor", "parallel-checks", "parallel-audits", "parallel-tests", "parallel-docs",
                 "parallel-multi-ticket", "create-tasks", "implement-code", "creating-stakeholder-decision-artifacts",
                 "jira-context", "chat-context", "security-check", "hipaa-check", "desgin-audit", "component-architecture",
                 "layout-architecture", "playwright-tests", "ui-mockup"]


def plugin_files():
    """Every text file of the plugin (and the repo CLAUDE.md), except the tests that hold these lists."""
    skip_dirs = {"tests", "__pycache__", ".git", "node_modules"}
    out = [REPO / "CLAUDE.md"]
    for p in ROOT.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & skip_dirs) and p.suffix in {".md", ".py", ".json", ".sh", ".html", ".mjs", ".yml", ".yaml", ".txt"}:
            out.append(p)
    return out


class Cleanup(unittest.TestCase):
    def test_removed_skills_stay_removed(self):
        for name in REMOVED_SKILLS:
            self.assertFalse((ROOT / "skills" / name).exists(), f"skills/{name} came back")

    def test_only_the_sdlc_command_remains(self):
        self.assertEqual(sorted(p.name for p in (ROOT / "commands").iterdir()), ["sdlc.md"])

    def test_kept_utility_skills_still_exist(self):
        for name in KEPT_SKILLS:
            self.assertTrue((ROOT / "skills" / name / "SKILL.md").is_file(), name)

    def test_no_third_party_plugin_is_referenced(self):
        hits = []
        for f in plugin_files():
            text = f.read_text(encoding="utf-8", errors="replace").lower()
            hits += [f"{f.relative_to(REPO)}: {n}" for n in THIRD_PARTY if n in text]
        self.assertEqual(hits, [])

    def test_nothing_points_at_a_removed_skill_or_command(self):
        hits = []
        for f in plugin_files():
            text = f.read_text(encoding="utf-8", errors="replace")
            for n in REMOVED_NAMES:
                if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text):
                    hits.append(f"{f.relative_to(REPO)}: {n}")
        self.assertEqual(hits, [])

    def test_old_design_docs_are_archived_with_a_banner(self):
        for rel in ("docs/archive/v1-sdlc-skill-execution-order.md", "docs/archive/specs/2026-08-03-chat-first-sdlc-design.md"):
            text = (REPO / rel).read_text(encoding="utf-8")
            self.assertTrue(text.startswith("> **HISTORICAL (v1).**"), rel)
        self.assertFalse((REPO / "docs" / "superpowers").exists())


if __name__ == "__main__":
    unittest.main()
