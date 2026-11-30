---
name: code-review
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Runs a structured code review on the current implementation. Invoked by jira-story-executor or directly. Reviews uncommitted working-tree changes, a specific ticket's changes, or a branch/PR passed via arguments. Triggers on \"review my changes\", \"review this code\", \"review PR 42\", \"review the feature branch\", \"code review for PCAT-8\"."
---

# code-review

Runs a structured code review on the current implementation.

**Invoked by:** `jira-story-executor`, or directly by the user.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "review my changes" / "review this code" | review uncommitted working-tree changes |
| "review PR 42" / "review the feature branch" | pass it via `$ARGUMENTS` and review that scope |
| "code review for PCAT-8" | review the changes made for that ticket |

---

## Input

Expects one of:
- `TICKET_KEY` set — reviews changes made for that ticket
- `$ARGUMENTS` — specific files, a PR number, or a branch to review
- Neither — reviews all uncommitted changes in the working tree

---

## STEP 1 — Prepare context

Before invoking the review, gather context:

```bash
# Uncommitted changes
git diff --stat

# Branch vs main
git diff main...HEAD --stat
```

Note the files changed, the ticket being implemented, and the acceptance criteria from `docs/$TICKET_KEY/tasks.md` if available.

---

## STEP 2 — Invoke superpowers:requesting-code-review

Invoke `/superpowers:requesting-code-review` now.

Pass the following context when invoking:

> "Review the code changes for **$TICKET_KEY**. Changed files: [list from Step 1]. Acceptance criteria: [from tasks.md]. Focus on: correctness, security, adherence to project conventions in `skills/nextjs-template/SKILL.md` and `skills/python-template/SKILL.md`, structural compliance with `skills/component-architecture/SKILL.md` (placement matrix + 4 extraction layers + pre-write checklist) and `skills/layout-architecture/SKILL.md` (HOC stack, route groups, middleware-only auth guard, route constants), and any missed edge cases."

Let `/superpowers:requesting-code-review` run fully. Do not interrupt it.

---

## STEP 2.5 — ponytail-review (over-engineering pass)

Invoke `ponytail:ponytail-review` on the same diff scope as STEP 1 (`git diff main...HEAD` or ticket changed files). Diff-scoped only — reinvented stdlib, unneeded deps, speculative abstractions, dead flexibility. One line per finding: location, problem, fix.

Merge its findings into STEP 3 as 🟢 SUGGESTION unless a finding also trips a correctness/security rule from STEP 2, in which case keep the higher severity.

---

## STEP 3 — Collect findings

From the review output, categorise findings:

| Severity | Label | Action |
| -------- | ----- | ------ |
| Blocking | 🔴 MUST FIX | Fix before proceeding |
| Important | 🟡 SHOULD FIX | Fix if time allows |
| Minor | 🟢 SUGGESTION | Optional improvement |

---

## STEP 4 — Fix blocking issues

For each 🔴 MUST FIX finding:

1. Read the flagged file
2. Apply the fix
3. Re-run compile/lint check:

```bash
# Frontend
cd frontend && npx tsc --noEmit 2>&1 | tail -10

# Backend
cd backend && python -m ruff check --fix . && python -m mypy . 2>&1 | tail -10
```

---

## STEP 5 — Save review report

```bash
mkdir -p docs/$TICKET_KEY
```

Write `docs/$TICKET_KEY/code-review-report.md`:

```markdown
# Code Review Report: $TICKET_KEY

**Date:** [date]
**Tool:** superpowers:requesting-code-review

## Summary

| Severity | Count | Status |
| -------- | ----- | ------ |
| 🔴 Blocking | [N] | Fixed |
| 🟡 Should fix | [N] | [Fixed/Deferred] |
| 🟢 Suggestions | [N] | Noted |

## Findings

### 🔴 Blocking (all fixed)
[list each finding + fix applied]

### 🟡 Should Fix
[list each finding + action taken]

### 🟢 Suggestions
[list for future reference]
```

---

## STEP 6 — Return summary

Return to caller with:

```
════════════════════════════════════════════════════
  code-review — Complete
════════════════════════════════════════════════════

  Ticket  : $TICKET_KEY
  Files   : [N] reviewed
  Report  : docs/$TICKET_KEY/code-review-report.md

  🔴 Blocking   : [N] — all fixed
  🟡 Should fix : [N] — [fixed/deferred]
  🟢 Suggestions: [N] — noted

  Status: ✅ Ready to proceed / ⚠️ Review findings above
════════════════════════════════════════════════════
```

---

## Next Step

Code review complete. Suggest to the user:

> **Step 6 of 12 →** Run `/unit-tests` to write and run Vitest + pytest unit tests, saving `docs/$TICKET_KEY/unit-test-report.md`.
