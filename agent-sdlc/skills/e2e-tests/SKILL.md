---
name: e2e-tests
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Write and run Playwright browser/E2E tests for a Jira ticket implementation; delegates to the playwright-tests skill. Invoked by jira-story-executor STEP 5 or directly. Triggers on \"run the E2E tests for PCAT-8\", \"write Playwright tests for this flow\", \"do the end-to-end / browser tests pass?\"."
---

# e2e-tests

Write and run Playwright browser/E2E tests for a Jira ticket implementation.

**Invoked by:** `jira-story-executor` STEP 5, or directly by the user.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "run the E2E tests for PCAT-8" | invoke this skill scoped to that ticket |
| "write Playwright tests for this flow" | author and run browser specs |
| "do the end-to-end / browser tests pass?" | run this skill and report results |

---

## Input

Requires:
- `TICKET_KEY`, `STORY_ID` — e.g. `CAT-8`, `US-001`
- `ACCEPTANCE_CRITERIA[]`, `TEST_CASES[]` — from ticket context

---

## STEP 1 — Invoke playwright-tests skill

Invoke the `playwright-tests` skill:

- `skill: "playwright-tests"`
- argument: `STORY_ID` (e.g. `"US-001"`)

The skill handles:
- Resolves TC/AC/FR context from `TEST_CASES[]` and `ACCEPTANCE_CRITERIA[]`
- Checks `playwright_tests/e2e/` for existing spec files
- Generates new spec if none found
- Runs via `npx playwright test --config=playwright_tests/playwright.config.ts`
- Max 2 fix iterations per failing test before skip
- Outputs `TC-XXX → AC-XXX → FR-XXX → story_id` traceability report

---

## STEP 2 — Commit screenshots

```bash
mkdir -p playwright_tests/test-results
git add playwright_tests/test-results/ 2>/dev/null || true
git diff --staged --quiet || git commit -m "chore: add E2E screenshots for feat $TICKET_KEY"
```

---

## STEP 3 — Save report

```bash
mkdir -p docs/$TICKET_KEY
```

Write `docs/$TICKET_KEY/e2e-report.md`:

```markdown
# E2E Test Report: $TICKET_KEY

**Date:** [date]
**Story:** $STORY_ID
**Tool:** Playwright

## Summary

| Total | Passed | Failed | Skipped |
| ----- | ------ | ------ | ------- |
| [N]   | [N]    | [N]    | [N]     |

## Test Results

| Test | TC | AC | Status | Notes |
| ---- | -- | -- | ------ | ----- |
| [test name] | TC-001 | AC-001 | ✅ PASS | — |
| [test name] | TC-002 | AC-002 | ❌ FAIL | [reason] |

## Screenshots

[list of committed screenshot paths]

## Traceability

| TC | AC | FR | Status |
| -- | -- | -- | ------ |
| TC-001 | AC-001 | FR-001 | ✅ |
```

---

## STEP 4 — Gate and return

**If any tests failed:**

Return failure summary to caller — caller posts to Jira and stops.

**If all pass:**

Return:
```
E2E tests  : $E2E_PASSED / $E2E_CHECKS passed ✅
Report     : docs/$TICKET_KEY/e2e-report.md
```

---

## Next Step

E2E tests passing. Suggest to the user:

> **Step 8 of 12 →** Run `/backend-tests` if there are backend artifacts, otherwise go straight to Step 9:
>
> **Step 9 of 12 →** Run `/traceability` — this is **mandatory**. It verifies every AC, FR, and TC is covered by the test results just generated. Do not skip this step. Traceability is required for healthcare compliance and is the authoritative evidence that the story is complete.
