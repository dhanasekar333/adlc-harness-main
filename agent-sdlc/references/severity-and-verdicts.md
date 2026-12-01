# Severity and verdicts (one vocabulary for the whole plugin)

| Level | Meaning | Effect |
| --- | --- | --- |
| P0 | Exploitable, data loss, PHI exposure, build broken | Always blocks the PR |
| P1 | Real defect or serious gap; wrong behaviour users will hit | Blocks if `gates.block_on_p1` is true, otherwise must be listed in the PR |
| P2 | Should fix, no user harm | Listed, never blocks |
| P3 | Nit / polish | Listed only if cheap |

Legacy words map: CRITICAL/BLOCKER → P0, HIGH/MAJOR → P1, MEDIUM → P2, LOW/MINOR/INFO → P3.

## Verdicts
- Code review: `APPROVED` | `NEEDS_FIXES` | `UNVERIFIED` (evidence missing; counts as not approved).
- Audits: `CLEAR` | `NEEDS REVIEW` | `BLOCKED` (any P0 = BLOCKED).
- Traceability: `ALL_VERIFIED` | `GAPS` | `FAILED`.

## Finding format (every reviewer/auditor emits this JSON line per finding)
`{"id":"F-001","severity":"P1","file":"src/a.ts","line":42,"claim":"...","evidence":"quoted code or output","fix":"..."}`
A finding without `evidence` is invalid and must be dropped by the reviewer.

## Status signals (printed by gates.py, pr_body.py, build_traceability.py)
| Signal | Meaning |
| --- | --- |
| ✅ PASS | passed |
| ❌ FAIL | failed or blocked |
| ⚠️ NOT RUN / SKIPPED | tooling absent or not executed (never counts as pass in strict mode) |
| 🟡 NO EVIDENCE | e2e test passed but no screenshot is linked to the AC |
| ⏳ PENDING | not run yet |
| ➖ N/A | out of scope for this change |
Gate rows: 🟢 satisfied, 🔴 blocking. Severity: 🔴 P0/P1, 🟡 P2, 🟢 P3.
Verdict icons: ✅ APPROVED / CLEAR, ❌ NEEDS_FIXES / BLOCKED, 🟡 NEEDS REVIEW, ⚠️ UNVERIFIED.
