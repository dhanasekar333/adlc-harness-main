---
name: playwright-testing
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Playwright E2E/UI tests. Triggers: story_id, Test Cases in issue, \"write playwright tests\", \"run playwright\"."
---

# Playwright Testing (Issue-Driven)

> ## ⛔ Working directory = the frontend app root (`frontend/`)
>
> All E2E test infrastructure lives **inside the frontend app**, not at the git repo root:
> `frontend/playwright_tests/e2e/*.spec.ts` and `frontend/playwright_tests/playwright.config.ts`.
> Every `npx playwright` / `npm run test:e2e` command below MUST run from `frontend/`
> (e.g. `cd frontend && npm run test:e2e`). The relative paths in this skill
> (`playwright_tests/playwright.config.ts`, `playwright_tests/e2e/…`) resolve from `frontend/`.
> Where this skill says "repo root", read it as **the frontend app root (`frontend/`)** —
> the config must live at `playwright_tests/playwright.config.ts` (never at `frontend/`'s
> root or the git repo root) so all outputs stay inside `playwright_tests/`.

## Overview

Issue-driven Playwright test generation and execution. Given a GitHub issue (story_id or full issue body), this skill:
1. Parses the issue's **Test Cases** section to understand what to test
2. Checks if Playwright tests already exist for this story
3. **If tests exist** → runs them; fixes failures up to **2 iterations** per failing test; then reports
4. **If no tests exist** → generates spec files annotated with traceability metadata, then runs them

---

## Inputs

This skill is invoked with one of:

| Input form | How to provide |
|---|---|
| Full issue body in context | Paste the issue; skill parses the Test Cases section |
| `story_id` (e.g., `US-001`) | Pass as skill argument; skill fetches the issue from Jira via the Atlassian MCP and parses its body |
| No args | Falls back to generic route/component scanning (original behavior) |

---

## Process Flow

```
┌─────────────────────────────────────────────────────────────┐
│  1. Parse Inputs                                            │
│     story_id OR issue body OR (no args → generic mode)      │
└──────────────────────────┬──────────────────────────────────┘
                           │
                    ┌──────▼──────┐
                    │ story_id?   │
                    └──┬──────┬───┘
                  yes  │      │  no, issue body?
                       │      └──► Parse Test Cases from issue text
                       ▼
          (no external CSVs — issue body is the only source)
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  2. Filter to E2E-automatable tests                         │
│     (automation_candidate = Yes AND test_type = E2E)        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  3. Detect project: package.json → start command, port      │
│     Load .env / .env.local for BASE_URL, TEST_* creds       │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────────────┐
│  4. Check if tests already exist for this story                │
│     Search playwright_tests/ for files containing story_id     │
│     or any TC-XXX / AC-XXX id from the resolved test list      │
└──────────────────────────┬─────────────────────────────────────┘
                           │
               ┌───────────┴───────────┐
          found│                       │not found
               ▼                       ▼
   ┌────────────────────┐   ┌────────────────────────────┐
   │  5a. Run existing  │   │  5b. Generate new spec file │
   │  tests             │   │  playwright_tests/e2e/      │
   └─────────┬──────────┘   │  <story_id>.spec.ts         │
             │              └──────────────┬──────────────┘
             │                             │
             └──────────┬──────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│  6. Playwright setup check + run tests                      │
│     npx playwright test <spec> --reporter=list              │
└──────────────────────────┬──────────────────────────────────┘
                           │
                    ┌──────▼──────┐
                    │ All pass?   │
                    └──┬──────┬───┘
                  yes  │      │  no
                       │      ▼
                       │  Fix loop (per failing test, max 2 iterations)
                       │      │
                       │      ▼
                       │  Skip tests that exceed iteration limit
                       │      │
                       └──────┤
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  7. Traceability report: every test → criteria_id + story   │
└─────────────────────────────────────────────────────────────┘
```

---

## Step-by-Step

### 1. Parse Inputs

#### If `story_id` argument provided (e.g., `/playwright-testing US-001`)

Fetch the issue from Jira via the Atlassian MCP:

```yaml
Tool: mcp__claude_ai_Atlassian__getJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <story_id>
```

Extract `fields.description` and proceed exactly as the "full issue body in context" branch below.

#### If full issue body is in context (no story_id arg)

Parse the issue text directly using these patterns:

```
## User Story
  → Extract: persona, story_id (from "Story ID: US-NNN" field), title

## Functional Requirements
  → Extract table rows: ID | Definition | Artifact
  → Build: {req_id: {definition, artifact}}

## Acceptance Criteria
  → Match: "AC-NNN [TEST_TYPE] (via FR-NNN)"
  → Extract Given/When/Then blocks beneath each entry

## Test Cases
  → Match: "TC-NNN 🤖 auto — <name> (via FR-NNN)"
  → Extract: "Pre:", "Steps:", "Expected:" sub-fields
  → automation_candidate = Yes when 🤖 marker is present
```

Build `TestPlan` objects:

```
TestPlan {
  test_id:      "TC-001"
  criteria_id:  "AC-001"
  story_id:     "US-001"
  requirement:  "FR-001"
  name:         "Queue loads with required columns"
  precondition: "Seed data loaded"
  steps:        "Open /requests page"
  expected:     "Queue displays request ID, member ID, ..."
  artifact:     "src/pages/RequestQueue.tsx"
  given:        "Given open prior authorization requests exist"
  when:         "when the user opens the work queue"
  then:         "then the table shows request ID, ..."
}
```

(`artifact` may be empty if not in issue.)

#### If no args and no issue body in context

→ Skip ahead to [Generic Mode](#generic-mode).

---

### 2. Filter to Automatable E2E Tests

From the resolved `TestPlan` list, keep only entries where:
- `test_type = E2E` (from the issue's `[E2E]` tag)
- `automation_candidate = Yes` (inferred from `🤖 auto` in the issue)

Log what is being skipped:
```
ℹ Skipping TC-003 (AC-003): test_type=Unit — not a Playwright target
ℹ Skipping TC-006 (AC-006): test_type=API — use an API test tool instead
ℹ Skipping TC-010 (AC-011): test_type=Governance — verified separately via traceability report
```

---

### 3. Detect Project

Read `package.json` at the repo root:
- Find `scripts.dev`, `scripts.start`, or `scripts.serve` → start command
- Detect port from `PORT`, `VITE_PORT`, or default to `3000`
- Detect framework from deps: `react`, `vue`, `@angular/core`, `svelte`
- If no `package.json` found → stop and tell the user this doesn't look like a frontend project

Load `.env` then `.env.local` (local overrides env):
- Extract `PORT`, `BASE_URL`, `VITE_PORT` for server URL
- Extract `TEST_USER`, `TEST_PASSWORD`, `TEST_EMAIL`, `TEST_TOKEN`
- **Never hardcode credentials in test files** — always use `process.env.TEST_*`
- If a route requires login but no creds found → skip auth tests with a logged reason

---

### 4. Check if Tests Already Exist

Search `playwright_tests/` directory for spec files containing any of:
- The `story_id` string (e.g., `US-001`)
- Any `criteria_id` from the test plan (e.g., `AC-001`)
- Any `test_id` from the test plan (e.g., `TC-001`)

Search paths (in order):
```
playwright_tests/e2e/<story_id>.spec.ts       ← exact filename match
playwright_tests/e2e/**/*.spec.ts             ← content search
playwright_tests/e2e/**/*.spec.tsx
playwright_tests/e2e/**/*.test.ts
playwright_tests/**/*.spec.ts                 ← broader fallback
```

**If match found** → collect the matching file paths → go to [Step 4.5](#45-ask-headless-mode).

**If no match found** → go to [Step 4.5](#45-ask-headless-mode) (tests will be generated first, then run).

---

### 4.5. Ask Headless Mode

**MANDATORY — ask this before running any Playwright tests. Do not skip.**

Ask the user:

> "Should I run Playwright tests in **headless mode** (no browser window, faster, good for CI) or **headed mode** (browser window visible, useful for debugging)?
>
> - **headless** — default, runs silently in background
> - **headed** — opens a real browser window so you can watch the tests run"

Wait for the answer. Store as `PLAYWRIGHT_MODE`.

| Answer | Flag to add | When to use |
|--------|-------------|-------------|
| headless (or default / no preference) | _(no flag — Playwright default)_ | CI, automated runs, fast feedback |
| headed | `--headed` | Debugging, demo, watching tests live |

Apply the flag to **all** `npx playwright test` commands in Steps 5a and 5b.

> **Default if user does not answer or says "doesn't matter":** headless (omit `--headed`).

---

### 5a. Run Existing Tests

Run only the matched spec file(s) from repo root, using per-story output dirs:

**bash/Linux/macOS:**
```bash
PLAYWRIGHT_HTML_REPORT=playwright_tests/playwright-report/<story_id> \
npx playwright test <matched-file> \
  --config=playwright_tests/playwright.config.ts \
  --output=playwright_tests/test-results/<story_id> \
  --headed
```

**PowerShell (Windows):**
```powershell
$env:PLAYWRIGHT_HTML_REPORT = "playwright_tests/playwright-report/<story_id>"
npx playwright test <matched-file> `
  --config=playwright_tests/playwright.config.ts `
  --output=playwright_tests/test-results/<story_id> `
  --headed
```

Collect pass/fail per test case. Proceed to [Step 6: Fix Loop](#6-fix-loop-per-failing-test).

---

### 5b. Generate New Tests

Create `playwright_tests/e2e/<story_id>.spec.ts`.

**File header** — always include traceability block:

```typescript
/**
 * Story:    US-001 — View prior authorization queue
 * Persona:  Intake Coordinator
 * Priority: High
 *
 * Covered:
 *   TC-001 → AC-001 → FR-001
 *
 * Auto-generated by playwright-testing skill.
 * Source: parsed from the Jira issue body (Test Cases + Acceptance Criteria sections).
 */
import { test, expect } from '@playwright/test';
```

**Structure: one `test.describe` per requirement**, tests inside named `[TC-NNN][AC-NNN] <name>`:

```typescript
test.describe('FR-001 — Prior authorization work queue', () => {

  // TC-001 → AC-001
  test('[TC-001][AC-001] Queue loads with required columns', async ({ page }) => {
    // Given: open prior authorization requests exist (seed data assumed loaded)
    // When: the user opens the work queue
    await page.goto('/requests');
    await page.waitForLoadState('networkidle');

    // Then: table shows all required columns
    const table = page.getByRole('table');
    await expect(table).toBeVisible();
    await expect(table).toContainText('Request ID');
    await expect(table).toContainText('Member ID');
    await expect(table).toContainText('Request Type');
    await expect(table).toContainText('Priority');
    await expect(table).toContainText('Status');
    await expect(table).toContainText('Due Date');
    await expect(table).toContainText('Missing Documents');
    await expect(table).toContainText('Reviewer');
    await expect(table).toContainText('Recommendation');
  });

});
```

**Test naming rule** — always prefix with `[TC-XXX][AC-XXX]`. This satisfies AC-011 (NFR-004): every test maps to a `criteria_id`.

**Selector priority** (most to least resilient):
1. `getByRole` with accessible name
2. `getByLabel` for form fields
3. `getByText` for buttons/links
4. `data-testid` attribute
5. CSS selector as last resort

**Use the `artifact` hint** from `traceability_matrix.code_artifact_hint` — read the source file before writing assertions to discover actual heading text, test IDs, and component structure:
- `src/pages/RequestQueue.tsx` → read to find column header text and table structure
- `src/components/QueueFilters.tsx` → read to find filter control names

**Auth guard** — if a route requires login but no test creds are available:
```typescript
test.skip(!process.env.TEST_USER, '[TC-001] Skipped: TEST_USER not set in .env');
```

---

### 6. Playwright Setup Check + Run

**All Playwright files live under `playwright_tests/`** — config, specs, results, report, and traces.

Directory layout (enforce this):
```
playwright_tests/
├── playwright.config.ts      ← config lives HERE — exact path, no exceptions
├── e2e/
│   └── <story_id>.spec.ts
├── test-results/
│   └── <story_id>/           ← per-story artifacts: screenshots, videos, traces
└── playwright-report/
    └── <story_id>/           ← per-story HTML report
```

> ⚠️ **Config MUST be at `playwright_tests/playwright.config.ts`.**
> NEVER create it at `playwright_tests/e2e/playwright.config.ts` or `playwright.config.ts` (repo root).
> If it exists in the wrong location, move it first:
> ```bash
> # Fix misplaced config — run before anything else
> [ -f playwright_tests/e2e/playwright.config.ts ] && mv playwright_tests/e2e/playwright.config.ts playwright_tests/playwright.config.ts
> [ -f playwright.config.ts ] && mv playwright.config.ts playwright_tests/playwright.config.ts
> ```
> Wrong config path = `testDir`, `outputDir`, `screenshot`, `video`, and `trace` all resolve incorrectly → no test results stored.

Before running, ensure `playwright_tests/playwright.config.ts` exists:

```typescript
// playwright_tests/playwright.config.ts (create if missing)
import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './e2e',
  outputDir: './test-results/default',  // always overridden per-run with --output
  reporter: [
    ['list'],
    ['html', {
      outputFolder: process.env.PLAYWRIGHT_HTML_REPORT || './playwright-report/default',
      open: 'never',
    }],
  ],
  use: {
    baseURL: process.env.BASE_URL || 'http://localhost:3000',
    screenshot: 'on',       // MUST be 'on' — never 'only-on-failure'. Screenshots required on every test for CI artifact collection.
    video: 'on',            // MUST be 'on' — never 'retain-on-failure'.
    trace: 'on',            // MUST be 'on' — never 'on-first-retry'.
  },
  webServer: {
    command: 'npm run dev',
    cwd: '../frontend',
    port: 3000,
    reuseExistingServer: !process.env.CI,
  },
});
```

> ⚠️ **`screenshot`, `video`, `trace` MUST all be `'on'`** — not `'only-on-failure'`, not `'retain-on-failure'`, not `'on-first-retry'`.
> The CI pipeline collects these artifacts after every run regardless of pass/fail. Using failure-only modes means passing tests produce zero screenshots and the PR gets no visual evidence.

Install browsers if not already installed:
```bash
npx playwright install --with-deps chromium
```

Run from **repo root** (always), passing per-story output dirs:

**bash/Linux/macOS:**
```bash
PLAYWRIGHT_HTML_REPORT=playwright_tests/playwright-report/<story_id> \
npx playwright test playwright_tests/e2e/<story_id>.spec.ts \
  --config=playwright_tests/playwright.config.ts \
  --output=playwright_tests/test-results/<story_id> \
  --headed
```

**PowerShell (Windows):**
```powershell
$env:PLAYWRIGHT_HTML_REPORT = "playwright_tests/playwright-report/<story_id>"
npx playwright test playwright_tests/e2e/<story_id>.spec.ts `
  --config=playwright_tests/playwright.config.ts `
  --output=playwright_tests/test-results/<story_id> `
  --headed
```

Never run `npx playwright test` from inside `playwright_tests/` without `--config` — `baseURL` will be unset and all `page.goto('/route')` calls will fail with "invalid URL".

---

### 7. Fix Loop (Per Failing Test)

Track `fix_count[test_id]`. Hard limit: **2 iterations**. Never attempt a third fix.

**Iteration 1** — targeted fix:

| Error pattern | Fix to apply |
|---|---|
| `Timeout waiting for selector` | Add `await page.waitForLoadState('networkidle')` before assertion |
| `Element not found` | Switch to `getByRole` — read source artifact file to find correct role/name |
| `Expected "X" received "Y"` | Read actual rendered text from snapshot; update assertion text to match |
| `net::ERR_CONNECTION_REFUSED` | Server not ready — add `await page.waitForURL(baseURL + route, { timeout: 15000 })` |

**Iteration 2** — alternative strategy:

- Switch selector strategy entirely: CSS → role → text → testid
- Simplify assertion: check visibility only instead of exact text content
- Add explicit `waitFor` with 10 000 ms timeout
- Re-read the `artifact` source file and compare rendered DOM with the expected text

**After iteration 2 — SKIP, log, and move on**:

```
⚠ SKIP: playwright_tests/e2e/US-001.spec.ts > [TC-001][AC-001] Queue loads with required columns
  Reason: table column headers not found after 2 fix attempts
  Action required: verify seed data is loaded and /requests route renders a <table>
```

Do not retry. Move immediately to the next failing test.

---

### 8. Traceability Report

After all tests complete, output:

```
Playwright Results — US-001: View prior authorization queue
──────────────────────────────────────────────────────────────
E2E Tests  playwright_tests/e2e/US-001.spec.ts

  FR-001 — Prior authorization work queue
    ✓  [TC-001][AC-001]  Queue loads with required columns

Traceability coverage
  TC-001 → AC-001 → FR-001 → US-001    ✓ mapped
  AC-011 (NFR-004): every test has [AC-XXX] tag  ✓ satisfied

Total: 1 passed, 0 skipped, 0 failed

Verify full traceability: re-read the Jira ticket and confirm every AC has at least one TC above.
```

**AC-011 compliance check**: before exiting, scan every generated/modified test title. If any test is missing an `[AC-XXX]` tag, add it.

---

### 9. Copy Screenshots to Confluence Evidence Folder ⛔

**MANDATORY — the `confluence` skill blocks publish if `docs/$TICKET_KEY/evidence/*.png` is empty.**

Playwright writes screenshots to `playwright_tests/test-results/<story_id>/` (because
`outputDir` + `screenshot: 'on'` in config), but the `confluence` skill reads from
`docs/$TICKET_KEY/evidence/`. Copy the PNGs over with deterministic, ordered names so
the Confluence page renders them in the right sequence with captions.

**Filter rule — copy only ticket-relevant screenshots:**

With `screenshot: 'on'`, Playwright captures every test automatically — usually one
PNG per test (the final state). Skip screenshots that are not directly tied to a
ticket AC/TC, and skip artifacts that aren't PNGs:

1. **Skip tests not tagged `[TC-XXX]` and `[AC-XXX]`** — the skill mandates these
   tags, but defensive: if any test lacks them, it's not a ticket deliverable.
2. **Skip skipped tests** — they have placeholder PNGs but no real evidence.
3. **Take only the LAST PNG per test directory** — multiple PNGs in one dir mean
   the test called `page.screenshot()` mid-test; those are noise. The auto-capture
   `*-final.png` (or last alphabetical) is the post-test final state.
4. **Skip trace `.zip` and video `.webm`** — Confluence wants images only.
5. **Drop the test-results directory before re-running** — Playwright wipes/merges
   per run; old evidence from a previous story can leak through if paths collide.

```bash
EVIDENCE_DIR="docs/$TICKET_KEY/evidence"
rm -rf "$EVIDENCE_DIR"
mkdir -p "$EVIDENCE_DIR"

SRC="playwright_tests/test-results/<story_id>"

if [ -d "$SRC" ]; then
  # Read Playwright's last-run report to know which tests passed/skipped/failed.
  # Skipped tests → drop. Failed tests → keep (still useful evidence in Confluence).
  declare -A SKIPPED
  if [ -f "$SRC/.last-run.json" ]; then
    while IFS= read -r T; do
      STATUS=$(echo "$T" | python3 -c "import sys,json; d=json.loads(sys.stdin.read()); print(d.get('status',''))" 2>/dev/null)
      TID=$(echo "$T" | python3 -c "import sys,json,re; d=json.loads(sys.stdin.read()); t=d.get('test','unknown'); print(re.sub(r'[^a-zA-Z0-9_-]+','-',t))" 2>/dev/null)
      [ "$STATUS" = "skipped" ] && SKIPPED["$TID"]=1
    done < <(python3 -c "import json,sys; d=json.load(open('$SRC/.last-run.json')); [print(json.dumps(s)) for s in d.get('statuses',[])]" 2>/dev/null)
  fi

  i=1
  while IFS= read -r PNG; do
    [ -z "$PNG" ] && continue
    # Filename stem = parent dir name (test title slugified by Playwright)
    STEM=$(basename "$(dirname "$PNG")")

    # Filter 1 — must have TC or AC tag in the test name
    if ! echo "$STEM" | grep -qE '\[(TC|AC)-[0-9]+\]'; then
      echo "  ↷ skip (no TC/AC tag): $STEM"
      continue
    fi

    # Filter 2 — skip if status was skipped (per last-run report)
    if [ -n "${SKIPPED[$STEM]:-}" ]; then
      echo "  ↷ skip (test was skipped): $STEM"
      continue
    fi

    # Filter 3 — take only the LAST PNG in the dir (final state, not intermediate)
    # If the dir has multiple PNGs (manual page.screenshot() calls), keep the
    # alphabetically-last one — Playwright names the final capture last.
    LAST_PNG=$(find "$(dirname "$PNG")" -maxdepth 1 -type f -name "*.png" 2>/dev/null | sort | tail -1)
    [ -z "$LAST_PNG" ] && continue

    NN=$(printf "%02d" "$i")
    DEST="$EVIDENCE_DIR/${NN}-${STEM}.png"
    cp "$LAST_PNG" "$DEST"
    i=$((i + 1))
    echo "  ✓ ${NN}-${STEM}.png"
  done < <(find "$SRC" -mindepth 2 -maxdepth 2 -type f -name "*.png" | sort)
fi

PNG_COUNT=$(ls "$EVIDENCE_DIR"/*.png 2>/dev/null | wc -l | tr -d ' ')
echo "✅ Copied $PNG_COUNT ticket-relevant screenshot(s) → $EVIDENCE_DIR/"
```

**Rules:**
- The numbered prefix (`01-`, `02-`, …) is what the Confluence page template
  (`SECTION 6` "📸 Playwright Evidence") uses to order the screenshots.
- Names match the test title slug — Confluence captions can map them back to
  `[TC-XXX][AC-XXX]` IDs via the test name in the title bar.
- **Do not call `page.screenshot()` inside tests for evidence capture.** Each
  manual call produces an intermediate PNG that the filter discards. If you need
  a specific state captured, name it as a separate test (`test('[TC-XXX][AC-XXX]
  captures X state', ...)`) so it gets its own auto-screenshot.
- If no screenshots survive the filter (no TC/AC-tagged tests, or all were
  skipped, or `screenshot` config was wrong), `$PNG_COUNT` is `0`. The
  `confluence` skill's pre-flight gate will then block publish — fix the run and
  re-run `/playwright-tests $TICKET_KEY` before re-running `/confluence`.
- Do NOT symlink — copy. Symlinks break when the per-run test-results directory
  is wiped by the next run.

After copying, also save the manifest so the Confluence step can recover captions:

```bash
cat > "$EVIDENCE_DIR/manifest.txt" <<EOF
# Playwright evidence manifest — story $TICKET_KEY
# filename | test_id | criteria_id | full test title
EOF
ls "$EVIDENCE_DIR"/*.png 2>/dev/null | sort | while IFS= read -r F; do
  [ -z "$F" ] && continue
  FNAME=$(basename "$F")
  STEM=${FNAME#[0-9][0-9]-}
  STEM=${STEM%.png}
  TC=$(echo "$STEM" | grep -oE 'TC-[0-9]+' | head -1)
  AC=$(echo "$STEM" | grep -oE 'AC-[0-9]+' | head -1)
  echo "$FNAME | ${TC:-?} | ${AC:-?} | $STEM" >> "$EVIDENCE_DIR/manifest.txt"
done
```

**Updated directory layout:**

```
playwright_tests/
├── playwright.config.ts
├── e2e/<story_id>.spec.ts
├── test-results/<story_id>/     ← Playwright raw output (per-run, may be wiped)
│   ├── .last-run.json           ← status report (skipped/passed/failed per test)
│   ├── <test-name>/             ← one dir per test
│   │   └── <test-name>.png      ← final-state PNG (only one when no manual page.screenshot calls)
│   └── test-failed-* /          ← failures still get a PNG (kept as evidence)
└── playwright-report/<story_id>/

docs/$TICKET_KEY/
└── evidence/                     ← Confluence-ready screenshots (persistent)
    ├── manifest.txt
    ├── 01-login-page-renders.png
    ├── 02-queue-table-has-columns.png
    └── …
```

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Hardcoding `localhost:3000` | Use `baseURL` from config, which reads `process.env.BASE_URL` |
| CSS selectors like `#root > div > button` | Use `getByRole('button', { name: '...' })` |
| Missing `await` before assertions | All Playwright assertions are async — always `await expect(...)` |
| Test name missing `[AC-XXX]` tag | Violates AC-011 (NFR-004) traceability — always include the tag |
| Killing server before test report | Always wait for full report before stopping dev server |
| Retrying a test more than 2 times | Hard limit: 2 iterations, then skip and log |
| Generating Playwright tests for Unit/API test_types | Only `test_type=E2E` entries belong in Playwright |
| Running from inside `playwright_tests/` without `--config` | `baseURL` is unset; `page.goto('/route')` fails. Always run from repo root with `--config=playwright_tests/playwright.config.ts` |
| Config at repo root (`playwright.config.ts`) | Config must live at `playwright_tests/playwright.config.ts` so all outputs (results, report, traces) stay inside `playwright_tests/` |
| Omitting `screenshot`/`video`/`trace` from config | Must be set to `'on'` — artifacts must generate on every run, not only on failure |
| Running without `--output` and `PLAYWRIGHT_HTML_REPORT` | Playwright wipes `test-results/` and overwrites `playwright-report/` before every run, destroying previous story results — always pass per-story paths |

---

## Generic Mode

Invoked when **no story_id and no issue body** are provided. Behaves as the original route/component scanner:

1. Read `package.json` → detect start command, port, framework
2. Load `.env` / `.env.local` for credentials
3. Start dev server
4. Scan `src/pages/`, `src/app/`, route config files → build `routes[]`
5. Scan `src/components/**` → build `components[]` (exclude `*.test.*`, `*.spec.*`, barrel `index.*`)
6. Use MCP browser tools to explore each route via snapshot
7. Generate `playwright_tests/e2e/<route>.spec.ts` per route
8. Generate `playwright_tests/components/<Component>.spec.tsx` per component
9. Run all, apply fix loop (max 2 iterations per test), report

**MCP tools used in generic mode:**

| Tool | When |
|---|---|
| `mcp__plugin_playwright_playwright__browser_navigate` | Navigate to each route |
| `mcp__plugin_playwright_playwright__browser_snapshot` | Capture accessible elements |
| `mcp__plugin_playwright_playwright__browser_take_screenshot` | Visual reference |
| `mcp__plugin_playwright_playwright__browser_fill_form` | Verify form fields exist |
| `mcp__plugin_playwright_playwright__browser_click` | Verify buttons are clickable |

---

## Quick Reference

```bash
# Install
npm install -D @playwright/test
npx playwright install chromium

# Run tests for a specific story — bash/Linux/macOS (always from repo root)
PLAYWRIGHT_HTML_REPORT=playwright_tests/playwright-report/US-001 \
npx playwright test playwright_tests/e2e/US-001.spec.ts \
  --config=playwright_tests/playwright.config.ts \
  --output=playwright_tests/test-results/US-001 \
  --headed

# Run tests for a specific story — PowerShell (Windows)
$env:PLAYWRIGHT_HTML_REPORT = "playwright_tests/playwright-report/US-001"
npx playwright test playwright_tests/e2e/US-001.spec.ts `
  --config=playwright_tests/playwright.config.ts `
  --output=playwright_tests/test-results/US-001 `
  --headed

# HTML report for a specific story
npx playwright show-report playwright_tests/playwright-report/US-001

# Artifacts location (per story — previous runs are preserved)
#   playwright_tests/test-results/<story_id>/   ← screenshots, videos, traces
#   playwright_tests/playwright-report/<story_id>/  ← HTML report
```
