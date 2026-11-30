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
