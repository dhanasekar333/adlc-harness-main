---
name: api-testing
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Jest API/integration tests. Triggers: story_id, test_type=API, \"write API tests\", \"test endpoints\"."
---

# API Testing (Jest, Issue-Driven, Parallel-Safe)

> ## ⛔ Working directory = the frontend app root (`frontend/`)
>
> All API test infrastructure lives **inside the frontend app**, not at the git repo root:
> `frontend/api_tests/specs/*.api.test.ts`, `frontend/api_tests/jest.config.js`,
> `frontend/api_tests/setup.ts`. Every `npx jest` / `npm run test:api` command below MUST
> run from `frontend/` (e.g. `cd frontend && npm run test:api`). The relative paths in this
> skill (`api_tests/jest.config.js`, `api_tests/specs/…`) resolve from `frontend/`.
> Where this skill says "repo root", read it as **the frontend app root (`frontend/`)**.
> The jest config still must NOT sit at the git repo root or the `frontend/` root — it
> belongs in `api_tests/` so it never sweeps up Vitest's `src/**/*.test.ts`.

## Overview

Issue-driven **API test** generation and execution with **Jest** + **supertest**. Given a GitHub/Jira issue (story_id or full issue body), this skill:

1. Parses the issue's **Test Cases** section to understand what to test
2. Filters to **API-automatable** tests (`test_type = API`, `automation_candidate = Yes`)
3. Checks if Jest API tests already exist for this story
4. **If tests exist** → runs them; fixes failures up to **2 iterations** per failing test; then reports
5. **If no tests exist** → generates spec files annotated with traceability metadata, then runs them

**Core design principle: complete isolation.** Everything this skill produces lives under `api_tests/` with its own Jest config, its own `testMatch`, and per-story output directories. This is what lets the API suite run **at the same time** as the Vitest/pytest unit suite and the Playwright E2E suite — three separate runners, three separate output trees, zero shared files. See [Parallel Execution](#parallel-execution).

---

## Why Jest (not Vitest) for API tests

| Concern | Decision |
|---|---|
| Unit tests already use Vitest | API tests use **Jest** so the two runners never share config, cache, or `testMatch` globs — they can run as separate OS processes simultaneously |
| HTTP assertions | **supertest** drives requests against a running server (`API_BASE_URL`) or an imported app |
| Isolation | Dedicated `api_tests/jest.config.js` with `roots: ['<rootDir>']` scoped only to `api_tests/` |

If the repo has no Jest yet, install it as a **dev dependency scoped to API tests only** — do not convert the unit suite.

---

## Inputs

This skill is invoked with one of:

| Input form | How to provide |
|---|---|
| Full issue body in context | Paste the issue; skill parses the Test Cases section |
| `story_id` (e.g., `US-001`) | Pass as skill argument; skill fetches the issue from Jira via the Atlassian MCP and parses its body |
| No args | Falls back to generic endpoint scanning (see [Generic Mode](#generic-mode)) |

---

## Process Flow

```
┌─────────────────────────────────────────────────────────────┐
│  1. Parse inputs: story_id OR issue body OR generic mode     │
└──────────────────────────┬──────────────────────────────────┘
                           ▼
          Resolve TestPlan (CSV lookup or issue parse)
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  2. Filter to API-automatable tests                         │
│     (test_type = API AND automation_candidate = Yes)        │
└──────────────────────────┬──────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  3. Detect service: base URL, auth, start command           │
│     Load .env / .env.local for API_BASE_URL, TEST_* creds   │
└──────────────────────────┬──────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  4. Check api_tests/specs/ for existing <story_id> specs    │
└──────────────────────────┬──────────────────────────────────┘
               ┌───────────┴───────────┐
          found│                       │not found
               ▼                       ▼
   ┌────────────────────┐   ┌────────────────────────────┐
   │  5a. Run existing  │   │  5b. Generate new spec       │
   │  specs             │   │  api_tests/specs/            │
   └─────────┬──────────┘   │  <story_id>.api.test.ts      │
             │              └──────────────┬──────────────┘
             └──────────┬──────────────────┘
                        ▼
┌─────────────────────────────────────────────────────────────┐
│  6. Jest setup check + run (scoped --config)                │
└──────────────────────────┬──────────────────────────────────┘
                    ┌──────▼──────┐
                    │ All pass?   │
                    └──┬──────┬───┘
                  yes  │      │  no → fix loop (max 2 per test) → skip+log
                       ▼      ▼
┌─────────────────────────────────────────────────────────────┐
│  7. Traceability report: every test → criteria_id + story   │
└─────────────────────────────────────────────────────────────┘
```

---

## Step-by-Step

### 1. Parse Inputs

#### If `story_id` argument provided (e.g., `/api-testing US-001`)

Fetch the issue from Jira via the Atlassian MCP:

```yaml
Tool: mcp__claude_ai_Atlassian__getJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <story_id>
```

Extract `fields.description` and proceed exactly as the "full issue body in context" branch below.

#### If full issue body is in context (no story_id arg)

Parse the issue text directly:

```
## User Story            → persona, story_id (from "Story ID: US-NNN"), title
## Functional Requirements → table rows: ID | Definition | Artifact
## Acceptance Criteria     → "AC-NNN [API] (via FR-NNN)" + Given/When/Then
## Test Cases             → "TC-NNN 🤖 auto — <name> (via FR-NNN)" + Pre/Steps/Expected
                            automation_candidate = Yes when 🤖 marker is present
```

Build `TestPlan` objects:

```
TestPlan {
  test_id:      "TC-006"
  criteria_id:  "AC-006"
  story_id:     "US-001"
  requirement:  "FR-002"
  name:         "POST /requests creates a prior-auth request"
  precondition: "Authenticated reviewer; clean DB"
  steps:        "POST /api/requests with valid body"
  expected:     "201 + JSON body with id, status=pending"
  artifact:     "backend/src/routes/requests.ts"
  given:        "Given a valid request payload"
  when:         "when POST /api/requests is called"
  then:         "then it returns 201 with the created resource"
}
```

(`artifact` may be empty if not in the issue.)

#### If no args and no issue body in context

→ Skip ahead to [Generic Mode](#generic-mode).

---

### 2. Filter to Automatable API Tests

From the resolved `TestPlan` list, keep only entries where:
- `test_type = API` (from the issue's `[API]` tag)
- `automation_candidate = Yes` (from the issue's `🤖 auto` marker)

Log what is being skipped:
```
ℹ Skipping TC-001 (AC-001): test_type=E2E — use the playwright-testing skill
ℹ Skipping TC-003 (AC-003): test_type=Unit — use the unit-tests skill
ℹ Skipping TC-010 (AC-011): test_type=Governance — verified separately via traceability report
```

> **Division of labor:** this skill owns `test_type=API` only. E2E → `playwright-testing`. Unit → `unit-tests` (Vitest/pytest). These three are designed to run in parallel — see [Parallel Execution](#parallel-execution).

---

### 3. Detect Service

Read `package.json` (repo root and/or `backend/`):
- Find `scripts.dev`, `scripts.start`, or `scripts.serve` → start command for the API
- Detect API port from `PORT`, `API_PORT`, or default `8000`
- Detect framework from deps: `express`, `fastify`, `@nestjs/core`, `koa`, `next` (route handlers)

Load `.env` then `.env.local` (local overrides):
- `API_BASE_URL` (e.g., `http://localhost:8000`) — the target for supertest. Fall back to `http://localhost:${API_PORT||8000}`
- `TEST_USER`, `TEST_PASSWORD`, `TEST_EMAIL`, `TEST_TOKEN` for auth
- **Never hardcode credentials or tokens in spec files** — always read `process.env.*`
- If an endpoint requires auth but no creds/token are found → skip those tests with a logged reason

> The API suite reuses the **already-running** backend (the same one Playwright's `webServer` starts, or a separately-running `npm run dev`). It does **not** start its own server on the same port — that would collide with Playwright. If no server is reachable at `API_BASE_URL`, start the backend once before the parallel run (see [Parallel Execution](#parallel-execution)).

---

### 4. Check if Tests Already Exist

Search `api_tests/specs/` for spec files containing any of: the `story_id`, any `criteria_id`, or any `test_id` from the plan.

Search paths (in order):
```
api_tests/specs/<story_id>.api.test.ts      ← exact filename match
api_tests/specs/**/*.api.test.ts            ← content search
api_tests/specs/**/*.api.test.js
api_tests/**/*.api.test.ts                  ← broader fallback
```

**If match found** → collect matching paths → go to [Step 5a](#5a-run-existing-tests).
**If no match found** → go to [Step 5b](#5b-generate-new-tests).

---

### 5a. Run Existing Tests

Run only the matched spec file(s) from repo root, with the scoped config and per-story output:

```bash
JEST_HTML_REPORT=api_tests/reports/<story_id>/report.html \
npx jest <matched-file> \
  --config=api_tests/jest.config.js \
  --runInBand \
  --outputFile=api_tests/results/<story_id>/results.json \
  --json
```

Collect pass/fail per test case. Proceed to [Step 7: Fix Loop](#7-fix-loop-per-failing-test).

> `--runInBand` keeps the API suite single-process so its DB writes don't race **within** the suite. The suite as a whole still runs concurrently with the Vitest and Playwright **processes** — process-level parallelism, not worker-level. If your tests are fully isolated (unique fixtures per test), you may drop `--runInBand` to let Jest use workers.

---

### 5b. Generate New Tests

Create `api_tests/specs/<story_id>.api.test.ts`.

**File header** — always include the traceability block:

```typescript
/**
 * Story:    US-001 — Create prior authorization request
 * Persona:  Intake Coordinator
 * Priority: High
 *
 * Covered:
 *   TC-006 → AC-006 → FR-002
 *
 * Auto-generated by api-testing skill.
 * Source: parsed from the Jira issue body (Test Cases + Acceptance Criteria sections).
 */
import request from 'supertest';

const BASE_URL = process.env.API_BASE_URL || 'http://localhost:8000';
const api = () => request(BASE_URL);
```

**Structure: one `describe` per requirement**, tests named `[TC-NNN][AC-NNN] <name>`:

```typescript
describe('FR-002 — Prior authorization request creation', () => {
  let authToken: string | undefined;

  beforeAll(async () => {
    // Auth guard — skip suite gracefully if no creds available
    if (process.env.TEST_TOKEN) {
      authToken = process.env.TEST_TOKEN;
    } else if (process.env.TEST_USER && process.env.TEST_PASSWORD) {
      const res = await api()
        .post('/api/auth/login')
        .send({ username: process.env.TEST_USER, password: process.env.TEST_PASSWORD });
      authToken = res.body?.token;
    }
  });

  // TC-006 → AC-006
  test('[TC-006][AC-006] POST /api/requests creates a request', async () => {
    // Given: a valid request payload (When): POST /api/requests
    const res = await api()
      .post('/api/requests')
      .set('Authorization', authToken ? `Bearer ${authToken}` : '')
      .send({ memberId: 'M-1001', requestType: 'imaging', priority: 'high' });

    // Then: 201 with the created resource
    expect(res.status).toBe(201);
    expect(res.body).toMatchObject({ status: 'pending' });
    expect(res.body).toHaveProperty('id');
  });

  // TC-007 → AC-007 (negative / contract test)
  test('[TC-007][AC-007] POST /api/requests rejects missing memberId with 422', async () => {
    const res = await api()
      .post('/api/requests')
      .set('Authorization', authToken ? `Bearer ${authToken}` : '')
      .send({ requestType: 'imaging' });

    expect(res.status).toBe(422);
    expect(res.body).toHaveProperty('errors');
  });
});
```

**Test naming rule** — always prefix with `[TC-XXX][AC-XXX]`. This satisfies AC-011 (NFR-004): every test maps to a `criteria_id`.

**What to assert for API tests** (in priority order):
1. **Status code** — the exact expected HTTP status (201, 200, 400, 401, 403, 404, 422, …)
2. **Response shape / contract** — required keys, types, nested structure (`toMatchObject`, `toHaveProperty`)
3. **Business values** — derived/computed fields match the expected_result
4. **Side effects** — a follow-up GET confirms the resource was created/updated/deleted
5. **Error contract** — negative cases return the documented error body, not a 500

**Use the `artifact` hint** from `traceability_matrix.code_artifact_hint` — read the route/controller source before writing assertions to discover the real path, status codes, and response schema:
- `backend/src/routes/requests.ts` → read to find the exact route path, method, and response body
- `backend/src/schemas/request.ts` → read to find required fields and validation rules

**Auth guard** — when an endpoint requires auth and no creds are available, skip rather than fail:
```typescript
const maybe = (process.env.TEST_TOKEN || process.env.TEST_USER) ? test : test.skip;
maybe('[TC-008][AC-008] GET /api/requests/:id returns the request', async () => { /* ... */ });
```

---

### 6. Jest Setup Check + Run

**All API-test files live under `api_tests/`** — config, specs, results, and reports.

Directory layout (enforce this):
```
api_tests/
├── jest.config.js            ← config lives HERE — exact path, no exceptions
├── setup.ts                  ← optional global setup (timeouts, env load)
├── specs/
│   └── <story_id>.api.test.ts
├── results/
│   └── <story_id>/           ← per-story results.json (machine-readable)
└── reports/
    └── <story_id>/           ← per-story HTML report
```

> ⚠️ **Config MUST be at `api_tests/jest.config.js`.**
> NEVER create it at the repo root (`jest.config.js`) and NEVER add a `jest` key to the root `package.json`.
> A root-level Jest config will pick up Vitest unit specs (`*.test.ts` under `src/`) and Playwright specs, breaking isolation and **destroying the ability to run the suites in parallel**. If a stray config exists, move/scope it first.

Before running, ensure `api_tests/jest.config.js` exists:

```javascript
// api_tests/jest.config.js (create if missing)
/** @type {import('jest').Config} */
module.exports = {
  // Scope Jest to ONLY this directory — never touch Vitest/Playwright specs.
  rootDir: __dirname,
  roots: ['<rootDir>/specs'],
  testMatch: ['**/*.api.test.ts', '**/*.api.test.js'],
  testPathIgnorePatterns: ['/node_modules/', '/playwright_tests/', '/dist/'],
  preset: 'ts-jest',
  testEnvironment: 'node',
  setupFilesAfterEnv: ['<rootDir>/setup.ts'],
  testTimeout: 30000,
  // Dedicated cache dir so a parallel Vitest/Playwright run never shares cache.
  cacheDirectory: '<rootDir>/.jest-cache',
  reporters: [
    'default',
    ['jest-html-reporter', {
      outputPath: process.env.JEST_HTML_REPORT || '<rootDir>/reports/default/report.html',
      includeFailureMsg: true,
    }],
  ],
};
```

```typescript
// api_tests/setup.ts (create if missing)
jest.setTimeout(30000);
```

Install dependencies **scoped to API testing** (do not touch the unit-test toolchain):
```bash
npm install -D jest ts-jest @types/jest supertest @types/supertest jest-html-reporter
```

Run from **repo root** (always), passing per-story output dirs:

```bash
JEST_HTML_REPORT=api_tests/reports/<story_id>/report.html \
npx jest api_tests/specs/<story_id>.api.test.ts \
  --config=api_tests/jest.config.js \
  --runInBand
```

Never run `npx jest` without `--config=api_tests/jest.config.js` — Jest would auto-discover a config (or none) and may sweep up unit/Playwright specs, breaking isolation.

---

### 7. Fix Loop (Per Failing Test)

Track `fix_count[test_id]`. Hard limit: **2 iterations**. Never attempt a third fix.

**Iteration 1** — targeted fix:

| Error pattern | Fix to apply |
|---|---|
| `ECONNREFUSED` / `connect ECONNREFUSED` | Server not running — ensure backend is up at `API_BASE_URL` before the run |
| `expected 201, got 401/403` | Auth missing/expired — verify `TEST_TOKEN`/login flow; read the route's auth middleware |
| `expected 201, got 404` | Wrong path — read the `artifact` route file for the exact mount path/prefix |
| `expected 201, got 422/400` | Payload doesn't match schema — read the validation schema for required fields |
| `Cannot read property 'token'` | Login response shape differs — read the auth controller for the real body key |
| `Timeout - Async callback not invoked` | Increase `testTimeout` or `await` a missing promise |

**Iteration 2** — alternative strategy:
- Re-read the controller/schema source and align the request body and expected status exactly
- Loosen over-strict assertions (assert status + key presence rather than deep equality) when the response includes nondeterministic fields (timestamps, ids)
- Add a `beforeAll` seed/cleanup step if the failure is state contamination

**After iteration 2 — SKIP, log, and move on**:
```
⚠ SKIP: api_tests/specs/US-001.api.test.ts > [TC-006][AC-006] POST /api/requests creates a request
  Reason: endpoint returned 500 after 2 fix attempts
  Action required: verify backend is running and DB is seeded; check backend logs
```
Do not retry. Move immediately to the next failing test.

---

### 8. Traceability Report

After all tests complete, output:

```
API Results — US-001: Create prior authorization request
──────────────────────────────────────────────────────────────
API Tests  api_tests/specs/US-001.api.test.ts

  FR-002 — Prior authorization request creation
    ✓  [TC-006][AC-006]  POST /api/requests creates a request
    ✓  [TC-007][AC-007]  POST /api/requests rejects missing memberId (422)

Traceability coverage
  TC-006 → AC-006 → FR-002 → US-001    ✓ mapped
  TC-007 → AC-007 → FR-002 → US-001    ✓ mapped
  AC-011 (NFR-004): every test has [AC-XXX] tag  ✓ satisfied

Total: 2 passed, 0 skipped, 0 failed

Verify full traceability: re-read the Jira ticket and confirm every AC has at least one TC above.
```

**AC-011 compliance check**: before exiting, scan every generated/modified test title. If any test is missing an `[AC-XXX]` tag, add it.

Optionally save `docs/$TICKET_KEY/api-test-report.md` (same table format as the other test skills) when invoked inside the SDLC flow.

---

## Parallel Execution

This is the headline requirement: the API (Jest) suite must run **at the same time** as the unit (Vitest/pytest) suite and the E2E (Playwright) suite. It works because the three runners share nothing:

| Suite | Runner | Config | Specs | Output dir | Cache |
|---|---|---|---|---|---|
| Unit (FE) | Vitest | `vitest.config.ts` | `src/**/*.test.ts` | `unit-test-results.txt` | Vitest default |
| Unit (BE) | pytest | `pytest.ini` | `backend/tests/` | `/tmp/pytest_results.txt` | pytest default |
| **API** | **Jest** | `api_tests/jest.config.js` | `api_tests/specs/**/*.api.test.ts` | `api_tests/results/<story>/` | `api_tests/.jest-cache` |
| E2E | Playwright | `playwright_tests/playwright.config.ts` | `playwright_tests/e2e/**` | `playwright_tests/test-results/<story>/` | Playwright default |

**Rules that preserve parallel-safety — never violate these:**
1. Jest config stays at `api_tests/jest.config.js` with `roots`/`testMatch` scoped to `api_tests/specs` — it must never match unit or Playwright specs.
2. No `jest` key in the root `package.json`; no root `jest.config.js`.
3. API specs use the suffix `.api.test.ts` (not `.test.ts`) so they're unmistakable and never collide with Vitest's `.test.ts` glob.
4. Each suite writes only to its own output dir. The API suite uses `api_tests/results/<story>/` and `api_tests/reports/<story>/`.
5. Start the backend **once** before the parallel run. API tests and Playwright both hit it via URL; neither should bind the API port itself during the run.

**Add package.json scripts** (root `package.json`):
```json
{
  "scripts": {
    "test:api": "jest --config=api_tests/jest.config.js",
    "test:unit": "vitest run",
    "test:e2e": "playwright test --config=playwright_tests/playwright.config.ts",
    "test:all": "concurrently -n unit,api,e2e -c blue,magenta,green \"npm:test:unit\" \"npm:test:api\" \"npm:test:e2e\""
  }
}
```
Install the runner: `npm install -D concurrently`.

**Or run them concurrently from bash** (no extra dependency) — launch all three, wait, and collect exit codes:
```bash
# Ensure the backend is up first (API + E2E both need it).
( cd backend && npm run dev ) >/tmp/api-server.log 2>&1 &
SERVER_PID=$!

# Fan out the three suites as separate processes.
npx vitest run > /tmp/unit.log 2>&1 & UNIT=$!
npx jest --config=api_tests/jest.config.js > /tmp/api.log 2>&1 & API=$!
npx playwright test --config=playwright_tests/playwright.config.ts > /tmp/e2e.log 2>&1 & E2E=$!

# Wait for each and capture its exit code.
wait $UNIT; UNIT_RC=$?
wait $API;  API_RC=$?
wait $E2E;  E2E_RC=$?
kill $SERVER_PID 2>/dev/null || true

echo "unit=$UNIT_RC api=$API_RC e2e=$E2E_RC"
[ $UNIT_RC -eq 0 ] && [ $API_RC -eq 0 ] && [ $E2E_RC -eq 0 ] || exit 1
```

> **DB contention caveat:** if the API suite and the E2E suite both write to the *same* database, parallel runs can interfere even though the files don't. Mitigate by giving the API suite its own schema/database (`TEST_DATABASE_URL` for API vs E2E), or by using transactional fixtures so each test rolls back. If isolation isn't possible, run E2E and API sequentially but keep the unit suite parallel — the unit suite touches no shared DB.

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Putting Jest config at repo root | Keep it at `api_tests/jest.config.js`; a root config sweeps up Vitest/Playwright specs and breaks parallelism |
| Naming specs `*.test.ts` | Use `*.api.test.ts` so Vitest's `.test.ts` glob never claims them and Jest never claims Vitest's |
| Running `npx jest` without `--config` | Always pass `--config=api_tests/jest.config.js` so scoping is enforced |
| Hardcoding tokens/credentials in specs | Read `process.env.TEST_TOKEN` / `TEST_USER` — never commit secrets |
| Hardcoding `http://localhost:8000` | Use `process.env.API_BASE_URL` with a fallback |
| API suite starting its own server on the API port | Reuse the running backend; binding the port collides with Playwright's `webServer` |
| Generating API tests for Unit/E2E `test_type`s | This skill owns `test_type=API` only — route others to `unit-tests` / `playwright-testing` |
| Test name missing `[AC-XXX]` tag | Violates AC-011 (NFR-004) traceability — always include the tag |
| Retrying a failing test more than twice | Hard limit: 2 iterations, then skip and log |
| Asserting deep-equality on responses with timestamps/ids | Assert status + key presence (`toMatchObject`/`toHaveProperty`) for nondeterministic fields |
| Parallel API + E2E sharing one DB | Give the API suite its own `TEST_DATABASE_URL` or transactional fixtures; else run those two sequentially |

---

## Generic Mode

Invoked when **no story_id and no issue body** are provided. Behaves as an endpoint scanner:

1. Read `package.json` (root + `backend/`) → detect start command, port, framework
2. Load `.env` / `.env.local` for `API_BASE_URL` and credentials
3. Ensure the backend is running (or start it)
4. Discover routes:
   - Express/Fastify/Koa → scan `backend/src/routes/**`, `app.use`/`router.<method>` registrations
   - NestJS → scan `*.controller.ts` for `@Get/@Post/@Put/@Delete` decorators
   - Next.js → scan `app/api/**/route.ts` and `pages/api/**`
   - OpenAPI/Swagger → if `openapi.json`/`swagger.json` exists, derive paths + expected status codes from it
5. Generate `api_tests/specs/<resource>.api.test.ts` per resource — a happy-path test per documented status plus one negative (validation/auth) test per write endpoint
6. Run all via `npx jest --config=api_tests/jest.config.js`, apply the fix loop (max 2 iterations per test), report

---

## Quick Reference

```bash
# Install (scoped to API tests only)
npm install -D jest ts-jest @types/jest supertest @types/supertest jest-html-reporter

# Run API tests for one story (always from repo root, always with --config)
JEST_HTML_REPORT=api_tests/reports/US-001/report.html \
npx jest api_tests/specs/US-001.api.test.ts \
  --config=api_tests/jest.config.js --runInBand

# Run the whole API suite
npx jest --config=api_tests/jest.config.js

# Run all three suites in parallel (separate processes, isolated outputs)
npm run test:all        # via concurrently, after adding scripts above
```
