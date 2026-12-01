# Gate matrix (computed by `scripts/gates.py`, never by prompt wording)

| Flag | Source file | Passes when |
| --- | --- | --- |
| CHECKS_PASSED | checks-summary.json | no failing/blocked check and zero secret-scan findings |
| BUILD_PASSED | checks-summary.json (build-frontend) | build exited 0, or `na` |
| CODE_REVIEW_PASSED | review-summary.json | verdict APPROVED, blocking_open == 0, and a fresh review ran after any fixes |
| UNIT_TESTS_PASSED / API_TESTS_PASSED / E2E_PASSED | tests-summary.json | total > 0, failed == 0, skipped == 0; or tier recorded in `facts.tiers_not_applicable` |
| FIGMA_CHECK_PASSED | figma-summary.json | `na` when no Figma link, else status pass |
| TRACEABILITY_PASSED | traceability-summary.json | ALL_VERIFIED |
| AUDITS_PASSED | audits-summary.json | zero P0, no BLOCKED / NEEDS REVIEW, HIPAA present when `has_phi` |
| DOCS_PUBLISHED | docs-summary.json | page created and URL recorded (Jira mode only) |

Statuses: `pass`, `fail`, `pending`, `na` (out of scope, always OK), `skipped` (tooling absent).
`skipped` is OK only in lenient (chat) mode or when waived via `state.py waive` with a reason.
A blocked tier (e.g. server not reachable) is `fail`, never `skipped`. Zero tests is `fail`.

Signals: see `severity-and-verdicts.md` (✅ pass, ❌ fail, ⚠️ not run, 🟡 no evidence, ➖ n/a).
TRACEABILITY_PASSED also fails on any AC marked NO_EVIDENCE (passing e2e test without a screenshot).
