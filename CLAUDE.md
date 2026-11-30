# CLAUDE.md

## Project

**{{PROJECT_NAME}}** — {{PROJECT_DESCRIPTION}}. Ships **agent-sdlc**, a Claude Code plugin automating the full SDLC: Jira story → code → tests → PR → Confluence docs.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | {{FRONTEND_FRAMEWORK}} (e.g. Next.js App Router — React + TypeScript) — `{{FRONTEND_DIR}}/` |
| Backend | {{BACKEND_LANGUAGE}} (e.g. Python, Node) — `{{BACKEND_DIR}}/` |
| Database | {{DATABASE}} (e.g. Supabase/Postgres) |
| Email | {{EMAIL_SERVICE}} (e.g. SendGrid) |
| Deployment | {{DEPLOYMENT_TARGETS}} (e.g. Vercel for frontend · {{CLOUD_PROVIDER}} for backend) |

## Testing

Three parallel tiers — all live under `{{FRONTEND_DIR}}/`, never at repo root.

| Tier | Tool | Location | Config |
|------|------|----------|--------|
| Unit (frontend) | {{UNIT_TEST_TOOL_FRONTEND}} (e.g. Vitest) | `{{FRONTEND_DIR}}/src/**/__tests__/` | `{{FRONTEND_DIR}}/vitest.config.ts` |
| Unit (backend) | {{UNIT_TEST_TOOL_BACKEND}} (e.g. pytest) | `{{BACKEND_DIR}}/tests/` | — |
| API | {{API_TEST_TOOL}} (e.g. Jest + supertest) | `{{FRONTEND_DIR}}/api_tests/specs/*.api.test.ts` | `{{FRONTEND_DIR}}/api_tests/jest.config.js` |
| E2E | {{E2E_TEST_TOOL}} (e.g. Playwright) | `{{FRONTEND_DIR}}/playwright_tests/e2e/*.spec.ts` | `{{FRONTEND_DIR}}/playwright_tests/playwright.config.ts` |

**Run:** `cd {{FRONTEND_DIR}} && npm run test:api` / `npm run test:e2e`

**Isolation rules:**
- Test config for each tier scoped to its own directory (e.g. `roots: ['<rootDir>/specs']` for Jest) — never put a test config at the frontend root (sweeps other tiers' specs). No duplicate test dirs at repo root.
- Each tier writes to its own output dir: `docs/$TICKET_KEY/{unit,api,e2e}-test-report.md`.

**Traceability (mandatory):** every test name embeds TC/AC IDs — `it('[TC-006][AC-006] ...')` / `def test_TC_003_...()`.

**PR gate:** all three tier flags must be `true` (or explicitly skipped with documented blocker).

## Environment & Services

Copy `.env.example` → `.env`:
- **{{DATABASE}}** — browser-safe public keys (e.g. `NEXT_PUBLIC_*`) vs. server-only secrets (service role key, DB password, access token, project ref).
- **{{EMAIL_SERVICE}}** — API key, from-address (server-only).
- **{{DEPLOYMENT_TARGETS}}** — org/project IDs, deploy tokens, scope.

**Secret hygiene:** never print, log, or commit secrets. Only browser-safe-prefixed vars (e.g. `NEXT_PUBLIC_`) reach the browser.

## Database Migration Rules

- Apply every migration **locally AND remotely** using the project's migration CLI (e.g. `supabase db push --local --include-all` then `supabase db push --include-all`).
- Document any encryption/extension-schema quirks here (e.g. pgcrypto search_path requirements, vault function-body checks).
- Use `IF EXISTS`, `CREATE OR REPLACE FUNCTION` — drift files must be idempotent.

## Frontend Architecture Skills

`agent-sdlc:component-architecture` and `agent-sdlc:layout-architecture` auto-load on frontend writes — do not invoke manually.

## UI Implementation Rules (MANDATORY)

The provided HTML file is the binding spec for every frontend ticket. No exceptions.

1. **HTML is ground truth** — match structure, copy/text, attributes (`id`, `name`, `type`, `aria-*`, `data-*`, input constraints), and styling hooks exactly. If a Jira ticket or verbal request contradicts the HTML, stop and surface the conflict before proceeding.
2. **No silent deviations** — any delta from the HTML MUST be declared in the PR description and Confluence page under "deviations from HTML".
3. **HTML file is the planning contract** — `Plan.md` must list the bound HTML file(s) and quote every divergence before implementation starts.
4. **Verify before merge** — attach a side-by-side diff (HTML vs. rendered DOM or Playwright snapshot). Zero unresolved deltas.
5. **Tests encode the contract** — assert on exact copy, attributes, structure from the HTML. Test names reference the HTML section (e.g. `[HTML-LOGIN-FORM] email input has type="email" required`).

## Commands

```bash
cd {{FRONTEND_DIR}} && npx tsc --noEmit    # TypeScript check
cd {{FRONTEND_DIR}} && npm run test:api    # API tier
cd {{FRONTEND_DIR}} && npm run test:e2e    # E2E tier
/jira-story-executor                       # Next open ticket (Jira mode)
/jira-story-executor {{TICKET_KEY}}        # Specific ticket (Jira mode)
/jira-story-executor --all                 # All open tickets (Jira mode)
/story-executor <feature description>      # Chat-first — no Jira ticket
/story-executor                            # Chat-first from the preceding conversation
/pr-review                                 # User-invocable only
/commit                                    # User-invocable only
```

## agent-sdlc SDLC Pipeline

`jira-story-executor` delegates each phase to its skill in fixed order:

| Step | Phase | Skill | Gate flag |
|------|-------|-------|-----------|
| 1 | Fetch + ticket state | `jira-context` | — |
| 2 | Plan + branch | `brainstorm` → `plan-diagram` (→ `ui-mockup` for UI) → `creating-stakeholder-decision-artifacts` (mandatory) | — |
| 3 | Task breakdown | `create-tasks` | — |
| 4 | Implement | `implement-code` (→ `supabase-migrations` if schema) | — |
| 5a | Static analysis | `parallel-checks` | `CHECKS_PASSED` |
| 5 | Code review | `code-review` | `CODE_REVIEW_PASSED` |
| 6–8 | Tests | `parallel-tests` | `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED` |
| 8b | UI fidelity | `figma-ui-check` | — |
| 9 | Traceability | `traceability` | — |
| 10 | Audits | `parallel-audits` | `AUDITS_PASSED` |
| 11 | Pull request | executor + `gh` (commits inline) | — |
| 12 | Documentation | `parallel-docs` → `confluence` | `DOCS_PUBLISHED` |

**Multi-ticket:** `--all` or ≥2 keys dispatches `parallel-multi-ticket` (one worktree-isolated subagent per ticket, dependency-sorted).

### Chat-first mode (no Jira) — `/story-executor`

`story-executor` runs the **same 12 steps** from a feature description typed in chat, for
when there is no Jira ticket. Two differences only:

- **Step 1 uses `chat-context`** (not `jira-context`): it builds the identical context
  object from the description, asks for any required field it can't extract (title + ≥1
  acceptance criterion — never fabricated), derives a **slug** used as `TICKET_KEY` (so
  `docs/$SLUG/` + branch `feature/$SLUG` fall out unchanged), sets `MODE=local`, and
  detects a `CAPABILITIES` map of which linters/type-checkers/build/test-runners the
  project actually has. No Atlassian MCP, no transitions/labels/comments.
- **Gate applicability + no Jira I/O:** a gate whose tooling is absent resolves to
  `SKIPPED (not applicable: <reason>)` — logged, not blocking, never a silent pass
  (`code-review` always runs). No Jira link-back/transition (Step 11); Confluence is
  optional and Jira-comment-free (Step 12). `create-tasks`, `traceability`, and
  `confluence` honor `MODE=local` and skip their Jira/backlink substeps while still writing
  every on-disk artifact.

Everything else (`brainstorm`, `implement-code`, `parallel-checks`, `code-review`,
`parallel-tests`, `parallel-audits`) is identical to Jira mode. See
`docs/superpowers/specs/2026-08-03-chat-first-sdlc-design.md`.

## ⛔ Mandatory SDLC Rules

0. **Use ONLY `agent-sdlc` skills** — no `superpowers:*`, `vercel:*`, or other plugins without explicit user approval. Always use the `agent-sdlc` equivalent.

1. **Skills drive every phase.** `jira-context` (or `chat-context` in chat-first mode) → `brainstorm` → `creating-stakeholder-decision-artifacts` → `create-tasks` → code. Never plan inline or hand-roll tasks. After every plan/brainstorm, a stakeholder decision artifact (`docs/$KEY/plan-decision-artifact.html`) is MANDATORY before approval. `Plan.md`, `plan-decision-artifact.html`, and `tasks.md` must all exist on disk before implementation.

2. **Branch at brainstorm time.** Cut `feature/$TICKET_KEY-<short-desc>` on plan approval, before any code.

3. **Confluence evidence page — no exceptions (Jira mode).** {{CONFLUENCE_SPACE}} space, via `agent-sdlc:confluence`. Must include: ticket details, Plan, user decisions, implementation log, test results, per-AC evidence. Jira comment links BOTH the PR and Confluence page (clickable markdown only; no bare `LETTERS-NUMBER` tokens). **Chat-first (`MODE=local`):** no Jira comment/backlink; Confluence is optional (published only if the user asks, as a standalone page). Evidence always lives on disk under `docs/$SLUG/`.

4. **UI matches HTML exactly.** See [UI Implementation Rules](#ui-implementation-rules-mandatory). Side-by-side verification required before merge.

5. **Code review is its own gate.** `parallel-checks` (5a) then `code-review` (5) then tests — in that order, never skipped, never substituted for each other.

6. **`/commit` and `/pr-review` are user-invocable only.** The executor commits inline; never auto-invokes these.

7. **PR gate — all applicable flags green.** No PR without `CHECKS_PASSED`, `CODE_REVIEW_PASSED`, `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED`, `AUDITS_PASSED`. Bypass only via literal `SKIP AND CREATE PR` from the user, logged as a warning. **Chat-first only:** a gate whose tooling is absent resolves to `SKIPPED (not applicable)` and counts as satisfied — provided the skip is logged with its reason (never a silent pass). `code-review` always runs. In Jira mode every flag must be truly green (the target stack always has the tooling).

8. **Artifacts are normal prose, never caveman.** `Plan.md`, `tasks.md`, reports, commit messages, PR body, Jira comments, Confluence pages — full prose required.

9. **Never edit this CLAUDE.md during a story run.** Context belongs in session memory and the Confluence evidence page.

## Plugin & Hooks

- Plugin config: `.claude-plugin/plugin.json` (agent-sdlc, KaushalBitcot)
- Hooks in `agent-sdlc/hooks/hooks.json`: PostToolUse on Bash (commit detection), Write/Edit on backend source (auto-format), PreToolUse (blocks dangerous commands, PII/PHI, `.env` edits)
