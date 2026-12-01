"""Every agent a skill launches must be a real agent, with a launch contract that names its inputs."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = {p.stem for p in (ROOT / "agents").glob("*.md")}
SKILLS = sorted((ROOT / "skills").glob("sdlc-*/SKILL.md"))
LAUNCH = re.compile(r"subagent_type:\s*`?([a-z0-9-]+)")


class LaunchContracts(unittest.TestCase):
    def test_every_launched_agent_exists(self):
        for skill in SKILLS:
            for agent in LAUNCH.findall(skill.read_text(encoding="utf-8")):
                self.assertIn(agent, AGENTS, f"{skill.parent.name} launches unknown agent {agent}")

    def test_skills_that_launch_agents_have_a_contract(self):
        for skill in SKILLS:
            text = skill.read_text(encoding="utf-8")
            mentions = [a for a in AGENTS if re.search(rf"`{a}`", text)]
            if mentions:
                self.assertIn("## Launch contract", text, f"{skill.parent.name} names agents {mentions} with no contract")

    def test_contracts_name_their_inputs(self):
        for skill in SKILLS:
            text = skill.read_text(encoding="utf-8")
            if "## Launch contract" not in text:
                continue
            section = text.split("## Launch contract", 1)[1]
            self.assertIn("KEY", section, skill.parent.name)
            self.assertTrue(LAUNCH.search(section), f"{skill.parent.name} contract has no subagent_type")

    def test_parameterised_agents_are_launched_with_their_parameter(self):
        """reviewer needs AXIS (quality|spec); auditor needs AUDIT (security|a11y|design|hipaa)."""
        review = (ROOT / "skills" / "sdlc-review" / "SKILL.md").read_text(encoding="utf-8")
        for axis in ("AXIS: quality", "AXIS: spec"):
            self.assertIn(axis, review)
        audit = (ROOT / "skills" / "sdlc-audit" / "SKILL.md").read_text(encoding="utf-8")
        for kind in ("AUDIT: security", "AUDIT: a11y", "AUDIT: design", "AUDIT: hipaa"):
            self.assertIn(kind, audit)
        for agent, params in (("reviewer", ("quality", "spec")), ("auditor", ("security", "a11y", "design", "hipaa"))):
            body = (ROOT / "agents" / f"{agent}.md").read_text(encoding="utf-8")
            for value in params:
                self.assertIn(value, body, f"{agent} does not describe {value}")

    def test_agents_that_were_folded_into_skills_stay_gone(self):
        self.assertEqual(
            AGENTS, {"planner", "implementer", "test-writer", "mockup-builder", "reviewer", "auditor"})

    def test_every_agent_is_launched_by_some_skill_or_is_a_known_script_only_agent(self):
        launched = set()
        for skill in SKILLS:
            launched |= set(LAUNCH.findall(skill.read_text(encoding="utf-8")))
        self.assertEqual(AGENTS - launched, set(), "agents that no skill launches")


if __name__ == "__main__":
    unittest.main()
