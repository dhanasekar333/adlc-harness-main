---
name: traceability
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Verify every requirement, acceptance criterion, and test case is covered, then save a full traceability report under docs/$TICKET_KEY/. Invoked by jira-story-executor STEP 7 (after tests complete) or directly. Triggers on \"check traceability for PCAT-8\", \"are all ACs / test cases covered?\", \"generate the traceability report\"."
---

# traceability

Verify every requirement, acceptance criterion, and test case is covered. Save a full traceability report.

**Invoked by:** `jira-story-executor` STEP 7 (after unit + E2E + backend tests complete), or directly.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "check traceability for PCAT-8" | run this skill scoped to that ticket |
| "are all ACs / test cases covered?" | run the requirement↔test coverage cross-check |
| "generate the traceability report" | run and save the full report under `docs/$TICKET_KEY/` |

---

## Input

Requires:
- `TICKET_KEY`, `STORY_ID`
- `LINKED_REQUIREMENTS[]`, `ACCEPTANCE_CRITERIA[]`, `TEST_CASES[]` — from ticket context
- `docs/$TICKET_KEY/e2e-report.md` — from e2e-tests skill
- `docs/$TICKET_KEY/backend-test-report.md` — from backend-tests skill
- `unit-test-results.txt` — from unit-tests skill

---

## STEP 1 — Load test results

```bash
cat unit-test-results.txt 2>/dev/null || echo "WARNING: unit test results missing"
cat docs/$TICKET_KEY/e2e-report.md 2>/dev/null || echo "WARNING: E2E report missing"
cat docs/$TICKET_KEY/backend-test-report.md 2>/dev/null || echo "WARNING: backend report missing"
```

---

## STEP 2 — Build traceability matrix

For each entry in `LINKED_REQUIREMENTS[]`, `ACCEPTANCE_CRITERIA[]`, `TEST_CASES[]`:

1. **Requirement** — verify code implements the stated FR/NFR/BR (cite file:line)
2. **Acceptance Criteria** — verify each AC is met (cite file:function)
3. **Test Case** — grep results files for `[TC-XXX]` → ✅ PASS / ❌ FAIL / ⚠️ NOT RUN

Build table:

| Requirement | Acceptance Criteria | Test Cases | Status | Evidence |
| ----------- | ------------------- | ---------- | ------ | -------- |
| FR-001 | AC-001, AC-002 | TC-001, TC-002 | ✅ PASS | file:line |
| FR-002 | AC-003 | TC-003 | ❌ FAIL | — |

---

## STEP 3 — Save report

```bash
mkdir -p docs/$TICKET_KEY
```

Write `docs/$TICKET_KEY/traceability-report.md`:

```markdown
# Traceability Report: $TICKET_KEY

**Date:** [date]
**Story:** $STORY_ID

## Overall Status: ✅ ALL VERIFIED / ⚠️ GAPS FOUND / ❌ CHECKS FAILED

## Requirements Coverage

| Requirement | Acceptance Criteria | Test Cases | Status | Evidence |
| ----------- | ------------------- | ---------- | ------ | -------- |
| FR-001 | AC-001, AC-002 | TC-001, TC-002 | ✅ PASS | file:line |

## Gaps / Failures

[list any uncovered ACs, failing TCs, or unimplemented FRs]

## Test Summary

| Suite | Passed | Total |
| ----- | ------ | ----- |
| Unit  | [N] | [N] |
| E2E   | [N] | [N] |
| Backend pytest | [N] | [N] |
```

---

## STEP 4 — Post to Jira

> **Local (chat) mode — `MODE=local`.** Skip this step entirely. There is no Jira ticket;
> the traceability matrix lives in `docs/$TICKET_KEY/traceability-report.md` (STEP 3) and
> is surfaced to humans via the PR body instead. Proceed directly to STEP 5's return.

```yaml
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  comment: "### 🔗 Traceability Matrix\n\n[full table from STEP 2]"
```

---

## STEP 5 — Gate and return

**If `❌ CHECKS FAILED`:**

Post a failure comment **only in Jira mode** (skip in `MODE=local`):

```yaml
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  comment: "### ❌ Traceability Check Failed\n\nFix the failures above and re-run."
```

Either way, return failure to caller — caller stops. The gate itself (below) applies in
both modes; only the Jira comment is Jira-specific.

**If `✅ ALL VERIFIED` or `⚠️ GAPS FOUND`:**

Return:
```
Traceability : ✅ VERIFIED (or ⚠️ GAPS)
Report       : docs/$TICKET_KEY/traceability-report.md
```

---

## Next Step

Traceability verified. Suggest to the user:

> **Step 10 of 12 →** Run `/security-check` for an OWASP audit — fix all blocking findings before creating the PR.

---

## ⚠️ MANDATORY — Traceability gates the PR

**The PR must NOT be created until this report shows all ACs as ✅ SATISFIED.**

If any AC shows ❌ FAIL or ⚠️ NOT RUN:
- Do not create the PR
- Fix the gap (implement missing code or add missing test)
- Re-run traceability until all pass

> An AC whose only verification was a test tier that was **skipped for lack of tooling**
> (chat mode, e.g. no Playwright configured) is reported as such — not as ❌ FAIL and not
> as falsely ✅. It does not block the PR, but the report names the unverified tier.

**Jira mode only** — post the traceability matrix as a Jira comment so reviewers can see
coverage at a glance (skip in `MODE=local`; the matrix goes in the PR body instead):

```yaml
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  issueIdOrKey: $TICKET_KEY
  body: (traceability matrix table as ADF)
```
