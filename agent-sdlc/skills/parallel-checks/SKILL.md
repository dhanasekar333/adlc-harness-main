---
name: parallel-checks
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Use when the SDLC code-review step needs to run all static checks concurrently instead of sequentially. Triggered by the code-review step of `jira-story-executor` (replaces/replaces-augments sequential STEP 3.5), or by requests like \"run all linters in parallel\", \"lint + typecheck + format together\", \"run static checks together\", \"speed up code review\". Dispatches one subagent per check — lint (ruff/eslint), typecheck (mypy/tsc), format (prettier/ruff format --check), secret scan, and design-audit — in a single Agent batch so they execute concurrently, then aggregates findings into a single pass/fail summary. Generic across projects; each subagent reads its own check skill or runs its tool directly so per-check rules stay unchanged."
---

# Parallel Checks — Concurrent Static Analysis

## Purpose

Run all post-implementation static checks at once instead of one-after-another. Independent checks run as parallel subagents in a single Agent batch:

| Check | Subagent scope | Tool |
|---|---|---|
| **Lint (backend)** | Python | `ruff check` |
| **Lint (frontend)** | TypeScript/JS | `eslint` |
| **Typecheck (backend)** | Python | `mypy` |
| **Typecheck (frontend)** | TypeScript | `tsc --noEmit` |
| **Format check** | All files | `prettier --check` / `ruff format --check` |
| **Secret scan** | Repo-wide | grep + `gitleaks` / `detect-secrets` |
| **Design audit** | UI files only | `design-audit` skill |
| **Architecture compliance** | UI files only | `component-architecture` + `layout-architecture` (cite on placement/HOC violations) |

Wall-clock = slowest single check, not the sum. A 2 min lint + 3 min typecheck + 1 min format + 4 min secret scan runs in ~4 min instead of ~10 min.

## When to invoke

- From `jira-story-executor` STEP 3.5 (replaces sequential code-review pass).
- Directly by the user: `/parallel-checks $TICKET_KEY` or "run all static checks in parallel for ICSCP-10".
- Skip checks that don't apply (e.g., backend lint when no Python files changed).

## Required inputs

- `TICKET_KEY` — e.g. `ICSCP-10`
- `CHANGED_FILES` — from `git diff main...HEAD --name-only`
- `ACCEPTANCE_CRITERIA[]` — from `docs/$TICKET_KEY/tasks.md`

If any input missing, fall back to sequential mode and report why.

---

## Process

### STEP 1 — Detect applicable checks (sync, fast)

Before dispatching, scan `CHANGED_FILES` to decide which checks apply. ~10s budget:

```bash
CHANGED=$(git diff main...HEAD --name-only)

# Backend checks apply if any *.py file changed
echo "$CHANGED" | grep -q '\.py$' && echo "APPLY:lint-backend" && echo "APPLY:typecheck-backend"

# Frontend checks apply if any TS/JS file changed
echo "$CHANGED" | grep -qE '\.(ts|tsx|js|jsx)$' && echo "APPLY:lint-frontend" && echo "APPLY:typecheck-frontend"

# Production build applies if any frontend file changed. REQUIRED for Next.js:
# `next build` runs route-type validation and other compile-time checks that
# `tsc --noEmit` does NOT catch (e.g. invalid Route export fields). A green
# typecheck is not a substitute for a green build.
echo "$CHANGED" | grep -qE '^frontend/.*\.(ts|tsx|js|jsx|css|scss)$' && echo "APPLY:build-frontend"

# Format check applies if any source file changed
echo "$CHANGED" | grep -qE '\.(py|ts|tsx|js|jsx|json|md|css|scss)$' && echo "APPLY:format"

# Secret scan always applies
echo "APPLY:secret-scan"

# Design audit applies only if UI files changed
echo "$CHANGED" | grep -qE '\.(tsx|jsx|vue|svelte|css|scss)$' && echo "APPLY:design-audit"
echo "$CHANGED" | grep -qE '\.(tsx|jsx|vue|svelte)$' && echo "APPLY:architecture"

# Impeccable a11y+responsive audit applies if UI files changed
echo "$CHANGED" | grep -qE '\.(tsx|jsx|vue|svelte|css|scss)$' && echo "APPLY:impeccable-audit"
```

Skip a check when no files in its scope changed. Never run a check that has no inputs — produces noise, slows the batch.

### STEP 2 — Dispatch subagents in parallel

Issue all applicable Agent tool calls in **one single message** so they execute concurrently. Each agent receives the same `TICKET_KEY` + `CHANGED_FILES` and a directive to run its specific check.

**Agent 1 — Backend lint (ruff):**
```
Run ruff lint for $TICKET_KEY.

1. Scope: $CHANGED_FILES filtered to *.py
2. Run: cd backend && ruff check $PY_FILES
3. Fix what you can without changing behavior.
4. Return pass/fail counts and remaining issues.

Return ONLY: {"check":"lint-backend","tool":"ruff","passed":N,"failed":N,"unfixable":[{"file":...,"line":...,"rule":...,"message":...}]}
```

**Agent 2 — Frontend lint (eslint):**
```
Run eslint for $TICKET_KEY.

1. Scope: $CHANGED_FILES filtered to *.{ts,tsx,js,jsx}
2. Run: cd frontend && npx eslint $TS_FILES
3. Fix what you can without changing behavior.
4. Return pass/fail counts and remaining issues.

Return ONLY: {"check":"lint-frontend","tool":"eslint","passed":N,"failed":N,"unfixable":[{"file":...,"line":...,"rule":...,"message":...}]}
```

**Agent 3 — Backend typecheck (mypy):**
```
Run mypy type-check for $TICKET_KEY.

1. Scope: $CHANGED_FILES filtered to *.py
2. Run: cd backend && python -m mypy $PY_FILES 2>&1 | tail -50
3. Surface type errors as findings; do not modify code.

Return ONLY: {"check":"typecheck-backend","tool":"mypy","passed":N,"failed":N,"findings":[{"file":...,"line":...,"message":...}]}
```

**Agent 4 — Frontend typecheck (tsc):**
```
Run TypeScript type-check for $TICKET_KEY.

1. Scope: $CHANGED_FILES filtered to *.{ts,tsx}
2. Run: cd frontend && npx tsc --noEmit 2>&1 | tail -50
3. Surface type errors as findings; do not modify code.

Return ONLY: {"check":"typecheck-frontend","tool":"tsc","passed":N,"failed":N,"findings":[{"file":...,"line":...,"message":...}]}
```

**Agent 4b — Frontend production build (only if `APPLY:build-frontend`):**
```
Run the production build for $TICKET_KEY.

1. Run: cd frontend && npm run build 2>&1 | tail -60
2. This is mandatory for Next.js: `next build` performs route-type validation
   and other compile-time checks that `tsc --noEmit` does not (e.g. an invalid
   Route export field, bad generateStaticParams types). A passing typecheck is
   NOT sufficient.
3. Surface the first build error verbatim as a finding; do not modify code.

Return ONLY: {"check":"build-frontend","tool":"next build","passed":0_or_1,"failed":0_or_1,"findings":[{"file":...,"message":...}]}
```

**Agent 5 — Format check (prettier + ruff):**
```
Run format check for $TICKET_KEY.

1. Scope: $CHANGED_FILES filtered to *.{ts,tsx,js,jsx,json,md,css,scss} + *.py
2. Run: cd frontend && npx prettier --check $FILES; cd backend && ruff format --check $PY_FILES
3. Auto-format files where safe (no semantic change).
4. Return remaining unformatted files.

Return ONLY: {"check":"format","tool":"prettier+ruff","passed":N,"failed":N,"unformatted":[...]}
```

**Agent 6 — Secret scan:**
```
Run secret scan for $TICKET_KEY.

1. Scope: entire repo
2. Grep for: API keys (sk-, AKIA, ghp_, sbp_, SG.), JWT tokens, private keys (-----BEGIN), password literals in code.
3. Run: gitleaks detect --source . --no-banner (if installed) OR the grep pattern above.
4. Any finding is a blocking P0 — fail loudly.

Return ONLY: {"check":"secret-scan","tool":"grep+gitleaks","passed":0_or_N,"failed":N,"findings":[{"file":...,"line":...,"pattern":...,"excerpt":...}]}
```

**Agent 7 — Design audit (only if UI files changed):**
```
Run design audit for $TICKET_KEY.

1. Read agent-sdlc/skills/desgin-audit/SKILL.md completely and follow it.
2. Scope: $CHANGED_FILES filtered to UI files (*.{tsx,jsx,vue,svelte,css,scss}).
3. Cite companion skills when violation is structural: component-architecture + layout-architecture.
4. Return pass/fail per design rule + unfixable findings.

Return ONLY: {"check":"design-audit","skill":"design-audit","rules_passed":N,"rules_failed":N,"findings":[...]}
```

**Agent 8 — Architecture compliance (only if UI files changed):**
```
Verify UI files comply with component-architecture + layout-architecture skills for $TICKET_KEY.

1. Read agent-sdlc/skills/component-architecture/SKILL.md and agent-sdlc/skills/layout-architecture/SKILL.md.
2. Scope: $CHANGED_FILES filtered to *.{tsx,jsx,vue,svelte} + **/layout.* + **/hoc/** + **/proxy.ts + **/middleware.ts + **/routes.ts.
3. Check each file against the placement matrix, extraction layers, HOC stack, middleware-only auth rule, route constants.
4. Cite the exact rule from the skill for every violation.

Return ONLY: {"check":"architecture","skills":["component-architecture","layout-architecture"],"rules_passed":N,"rules_failed":N,"findings":[{"file":...,"line":...,"rule":...,"skill_ref":...,"fix":...}]}
```

**Agent 9 — Impeccable a11y + responsive audit (only if UI files changed):**
```
Run an accessibility and responsive-layout audit for $TICKET_KEY using the impeccable skill.

1. Invoke the `impeccable` skill with sub-command `audit` on the following UI files:
   $CHANGED_FILES (filtered to *.tsx, *.jsx, *.css, *.scss)
   Command: /impeccable audit <changed UI files joined by space>
2. The audit covers: WCAG 2.1 AA contrast ratios, keyboard reachability, ARIA semantics,
   focus visibility, responsive breakpoints, text overflow, touch-target sizes.
3. Return P0 (blocks gate), P1 (should fix), P2 (nice to have) findings with file:line.

Return ONLY: {
  "check":"impeccable-audit",
  "skill":"impeccable",
  "p0":[{"file":...,"line":...,"rule":...,"fix":...}],
  "p1":[...], "p2":[...],
  "summary":"N P0, N P1, N P2"
}
```

Each agent is fully self-contained — they read their own skill (or run their tool directly) and return structured JSON. No cross-agent coordination needed because checks are read-only or scope-isolated.

### STEP 3 — Aggregate results

After all agents return, build the summary:

```json
{
  "ticket": "$TICKET_KEY",
  "wall_clock_seconds": 241,
  "checks": {
    "lint-backend":      {"tool":"ruff",   "passed":0,"failed":0,"skipped":true},
    "lint-frontend":     {"tool":"eslint", "passed":42,"failed":0,"skipped":false},
    "typecheck-backend": {"tool":"mypy",   "passed":0,"failed":0,"skipped":true},
    "typecheck-frontend":{"tool":"tsc",    "passed":17,"failed":0,"skipped":false},
    "format":            {"tool":"prettier+ruff","passed":8,"failed":0,"skipped":false},
    "secret-scan":       {"tool":"grep+gitleaks","passed":1,"failed":0,"skipped":false},
    "design-audit":      {"skill":"design-audit","rules_passed":12,"rules_failed":0,"skipped":true},
    "architecture":      {"skills":["component-architecture","layout-architecture"],"rules_passed":8,"rules_failed":0,"skipped":false},
    "impeccable-audit":  {"skill":"impeccable","p0":0,"p1":2,"p2":3,"skipped":false}
  },
  "blocking_findings": 0,
  "all_passed": true
}
```

### STEP 4 — Set gate flag

| Flag | Set true when |
|---|---|
| `CHECKS_PASSED` | every applicable check has `failed === 0 && unfixable.length === 0` AND no `secret-scan` finding AND (when `build-frontend` applied) the production build passed |

> **Build is a hard sub-gate.** If `build-frontend` ran and returned `passed:0`, set
> `CHECKS_PASSED=false` regardless of other checks — a broken `next build` cannot reach the
> PR gate. `tsc` passing does not override a failing build.

If `secret-scan` finds anything, set `CHECKS_PASSED=false` immediately and surface the finding as P0. Secret leaks block the PR gate regardless of other check results.

---

## Isolation rules (parallel-safe)

Each check runs in its own directory or scans disjoint file types. No write conflicts when auto-formatting:

| Check | Scope | Write permission |
|---|---|---|
| lint-backend | `backend/**/*.py` | auto-fix OK |
| lint-frontend | `frontend/src/**/*.{ts,tsx,js,jsx}` | auto-fix OK |
| typecheck-backend | `backend/**/*.py` | read-only |
| typecheck-frontend | `frontend/src/**/*.{ts,tsx}` | read-only |
| format | repo-wide source files | auto-format OK |
| secret-scan | repo-wide | read-only |
| design-audit | UI files | read-only |
| architecture | UI + HOC + middleware files | read-only |

When two checks would both auto-edit (e.g., eslint --fix and prettier), prefer running format-check LAST. It picks up whatever lint left behind.

If two agents must edit the same file (rare), use `isolation: "worktree"` per Agent call. Worktree auto-cleans on success.

---

## Failure handling

| Situation | Action |
|---|---|
| One check fails, others pass | Surface unfixable findings; let executor decide (default: fix in isolation, re-run only that check) |
| All pass | Set `CHECKS_PASSED=true`; proceed to STEP 4 (parallel-tests) |
| `secret-scan` finds anything | Set `CHECKS_PASSED=false`; P0; do not auto-proceed — surface finding + location to user immediately |
| Subagent returns malformed JSON | Re-prompt once; if still malformed, treat as `failed: -1` |
| Wall clock > 15 min for any check | Send a no-op interrupt (agent finishes current item); flag timeout |

---

## Outputs

Per check: structured JSON return + any auto-fixes applied.
Aggregate: the JSON shape above, written to `docs/$TICKET_KEY/parallel-checks-summary.json`.

The `code-review` skill reads this summary in addition to its own structured review output.

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Dispatching agents sequentially across multiple messages | Issue all Agent calls in **one** message so they run concurrently |
| Running lint on backend when no Python files changed | Filter by `CHANGED_FILES`; skip inapplicable checks |
| Auto-applying secret-scan "fixes" (e.g., deleting the line) | Secret-scan is read-only; secrets require human review and credential rotation |
| Treating lint warnings as errors | `failed === N` only when lint exits non-zero; warnings don't fail the gate |
| Letting format-check and eslint --fix race on the same file | Run format-check LAST so it picks up lint's edits |
| Aggregating results before all agents return | Wait for the full Agent batch; partial aggregation causes race in flag state |

---

## Quick Reference

```
Invoke: from jira-story-executor STEP 3.5 (replaces sequential code-review pass)
        or /parallel-checks $TICKET_KEY

Dispatch (single message, up to 8 Agent calls):
  Agent 1 → ruff                → lint-backend
  Agent 2 → eslint              → lint-frontend
  Agent 3 → mypy                → typecheck-backend
  Agent 4 → tsc                 → typecheck-frontend
  Agent 5 → prettier + ruff     → format
  Agent 6 → grep + gitleaks     → secret-scan   (always run)
  Agent 7 → design-audit skill  → design-audit   (UI only)
  Agent 8 → arch skills         → architecture   (UI only)

Aggregate → parallel-checks-summary.json + CHECKS_PASSED flag
```