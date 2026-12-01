"""The audit checklists are the auditor's only source of rules. Pin the key rules so they cannot be thinned out unnoticed."""
import unittest
from pathlib import Path

REFS = Path(__file__).resolve().parent.parent / "references"

MUST_CONTAIN = {
    "security-checklist.md": [
        "No hardcoded credentials, API keys, tokens, or passwords in code",
        "No SQL injection: parameterized queries used",
        "SMART on FHIR launch context validated",
        "pip-audit",
        "CORS configured to specific origins",
        "Session cookies have `HttpOnly` and `Secure` flags set",
        "Auto-escalation triggers",
        "Secrets in code = immediate BLOCKED",
        "RLS enabled on every new",
    ],
    "hipaa-checklist.md": [
        "BAA (Business Associate Agreement) in place with each one",
        "Scan the change set (the `DIFF` input) for these PHI patterns",
        "PHI encrypted at rest (AES-256 or equivalent)",
        "minimum 6 years per HIPAA",
        "60-day notification rule",
        "PHI in logs is a breach risk",
        "v1 `COMPLIANT` = `CLEAR`",
    ],
    "design-checklist.md": [
        "Phase 1: Detect the token system",
        "Hard-coded hex colors",
        "Arbitrary Tailwind color values",
        "prefers-reduced-motion",
        "Hygiene Scorecard",
        "Invent a token system to cite against",
        "the a11y audit (`AUDIT: a11y`)",
        "responsive at 375 / 768 / 1280",
        "Flow diagram palette",
    ],
    "a11y-checklist.md": ["WCAG 2.2 AA", "2.4.7 Focus visible", "2.5.8 Target size (minimum)", "1.4.3 Contrast (minimum)",
                          "4.1.2 Name, role, value", "aria-describedby", "Not ported from v1"],
}

MUST_NOT_CONTAIN = ["Ask the user", "/security-check", "/hipaa-check", "Step 11 of 12", "PR Gate", "Save report"]


class Checklists(unittest.TestCase):
    def test_key_rules_are_present(self):
        for name, anchors in MUST_CONTAIN.items():
            text = (REFS / name).read_text(encoding="utf-8")
            for anchor in anchors:
                self.assertIn(anchor, text, f"{name}: missing '{anchor}'")

    def test_interactive_v1_parts_are_gone(self):
        for name in ("security-checklist.md", "hipaa-checklist.md", "design-checklist.md"):
            text = (REFS / name).read_text(encoding="utf-8")
            for bad in MUST_NOT_CONTAIN:
                self.assertNotIn(bad, text, f"{name}: leftover v1 text '{bad}'")

    def test_checklists_are_substantial(self):
        """The first v2 versions were 6-line summaries. Fail if a checklist shrinks back."""
        for name, minimum in (("security-checklist.md", 80), ("hipaa-checklist.md", 90), ("design-checklist.md", 120),
                              ("a11y-checklist.md", 50)):
            lines = (REFS / name).read_text(encoding="utf-8").count("\n")
            self.assertGreaterEqual(lines, minimum, name)


class VerdictRules(unittest.TestCase):
    def test_design_hygiene_findings_never_force_needs_review(self):
        text = (REFS / "design-checklist.md").read_text(encoding="utf-8")
        self.assertIn("return `CLEAR` unless there is a P0", text)
        self.assertNotIn("WARN or FAIL = `NEEDS REVIEW`", text)

    def test_a11y_returns_clear_unless_p0(self):
        text = (REFS / "a11y-checklist.md").read_text(encoding="utf-8")
        self.assertIn("return `CLEAR` unless there is a P0", text)

    def test_hygiene_findings_do_not_fail_the_audits_gate(self):
        """End to end through record_summary and gates: P2 findings with a CLEAR verdict keep AUDITS_PASSED green."""
        import sys
        sys.path.insert(0, str(REFS.parent / "scripts"))
        import gates
        import record_summary
        findings = [{"id": "F-1", "severity": "P2", "file": "a.tsx", "line": 3, "claim": "hard-coded hex", "evidence": "#f5f5f5", "fix": "token"}]
        with __import__("tempfile").TemporaryDirectory() as d:
            record_summary.record("audit", Path(d), {"verdict": "CLEAR", "findings": findings}, "design", block_p1=False)
            summary = record_summary.read_json(Path(d) / "audits-summary.json")
            self.assertEqual(gates.audits_flag(summary, {}, False)["status"], "pass")
            # an auditor that wrongly escalates mild concern DOES block: this is why the checklist forbids it
            record_summary.record("audit", Path(d), {"verdict": "NEEDS REVIEW", "findings": findings}, "design", block_p1=False)
            summary = record_summary.read_json(Path(d) / "audits-summary.json")
            self.assertEqual(gates.audits_flag(summary, {}, False)["status"], "fail")


if __name__ == "__main__":
    unittest.main()
