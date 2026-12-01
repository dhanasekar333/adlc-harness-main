> **HISTORICAL (v1).** This describes the old v1 pipeline, which was removed. The current design is in `agent-sdlc/ARCHITECTURE.md`. The files it names are in git tag `v2-before-v1-removal`.

# SDLC Skill Execution Order

How `agent-sdlc` runs the full software development lifecycle. The executor command is an **orchestrator** — it does no work itself. It delegates each phase to the one skill that owns it, in a fixed order, and only advances after that skill's declared output is verified on disk.

Two entry points drive the identical 12-step pipeline:

- **`/jira-story-executor`** — Jira mode. Starts from a Jira ticket.
- **`/story-executor`** — chat-first mode. Starts from a feature description typed in chat (no Jira). Sets `MODE=local`.

The only differences are Step 1 (context source) and how gates/Jira I/O behave. Everything between is the same.

---

## The canonical 12-step pipeline

| Step | Phase | Skill(s) invoked | Produces on disk | Gate flag |
|------|-------|------------------|------------------|-----------|
| 1 | Fetch + context | `jira-context` (Jira) **or** `chat-context` (chat-first) | context object; ticket → *In Progress* + `claude-assigned` (Jira only) | — |
| 2 | Plan + branch | `brainstorm` → `plan-diagram` → (`ui-mockup` if UI) → `creating-stakeholder-decision-artifacts` | `Plan.md`, `plan-decision-artifact.html`, `USER_DECISIONS`, **feature branch** | — |
| 3 | Task breakdown | `create-tasks` | `tasks.md` | — |
| 4 | Implement | `implement-code` → (`supabase-migrations` if schema) | source code, `implementation-report.md` | — |
| 5a | Static analysis | `parallel-checks` | `parallel-checks-summary.json` | `CHECKS_PASSED` |
| 5 | Code review | `code-review` | `code-review-report.md` | `CODE_REVIEW_PASSED` |
| 6–8 | Tests (unit · API · E2E) | `parallel-tests` → `unit-tests`, `api-tests`, `playwright-tests` | `unit-test-report.md`, `api-test-report.md`, `e2e-report.md`, `evidence/*.png` | `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED` |
| 8b | UI fidelity (UI + Figma only) | `figma-ui-check` | `figma-checks/reports/*.md` | — |
| 9 | Traceability | `traceability` | `traceability-report.md` | — |
| 10 | Audits | `parallel-audits` → `security-check` / `desgin-audit` / `hipaa-check` | `parallel-audits-summary.json`, `security-report.md` | `AUDITS_PASSED` |
| 11 | Pull request | executor + `gh` (commits inline) | PR URL, pushed branch | — |
| 12 | Documentation | `parallel-docs` → `confluence` | Confluence page, Jira comment, README diff | `DOCS_PUBLISHED` |

**Fixed order — never reordered, never skipped:** implement → static checks → code review → tests → traceability → audits → PR → docs.

---

## Linear flow

```
STEP 1   jira-context / chat-context      build context object
   │
STEP 2   brainstorm                       clarify + explore + plan
         └─ plan-diagram                  Mermaid flow diagrams
         └─ ui-mockup          (UI only)  rendered HTML preview
         └─ creating-stakeholder-         decision artifact (MANDATORY)
            decision-artifacts            → cut feature branch on APPROVED
   │                                       ⛔ WAIT for user APPROVED
STEP 3   create-tasks                     tasks.md (implement-code hard-stops without it)
   │
STEP 4   implement-code                   code, task-by-task
         └─ supabase-migrations (schema)  local reset → remote push (user APPLY)
   │
STEP 5a  parallel-checks                  lint · typecheck · format · secret-scan · design
   │                                       gate: CHECKS_PASSED
STEP 5   code-review                      logic/correctness/security/conventions
   │                                       fix every 🔴, gate: CODE_REVIEW_PASSED
STEP 6-8 parallel-tests                   unit + API + E2E concurrently
         ├─ unit-tests    (Vitest+pytest) UNIT_TESTS_PASSED
         ├─ api-tests     (Jest+supertest) API_TESTS_PASSED
         └─ playwright-tests   (E2E)       PLAYWRIGHT_PASSED
   │                                       bridge PNGs → docs/$KEY/evidence/
STEP 8b  figma-ui-check    (UI + Figma)   property-by-property design check
   │
STEP 9   traceability                     requirement ↔ AC ↔ TC matrix
   │
STEP 10  parallel-audits                  security · design · a11y · HIPAA(if PHI)
         ├─ security-check                → security-report.md
         ├─ desgin-audit                   DESIGN.md conformance
         └─ hipaa-check   (HAS_PHI only)
   │                                       gate: AUDITS_PASSED (zero P0)
STEP 11  executor + gh                    ⛔ PR gate: all flags green
   │                                       commit inline → push → gh pr create
STEP 12  parallel-docs → confluence       Confluence page + Jira comment + README
                                          gate: DOCS_PUBLISHED
```

---

## Companion skills — auto-load, never invoked by hand

Fire automatically on every frontend write inside `implement-code`, `parallel-checks`, and `parallel-audits`:

- `component-architecture`
- `layout-architecture`

Never call directly. Ensure the skills that load them actually run.

---

## User-invocable only — never auto-invoked

`disable-model-invocation: true`. The executor commits inline; a human may run these manually:

- `/commit`
- `/pr-review`

---

## Gate flags — PR blocked until all applicable green

```
CHECKS_PASSED   CODE_REVIEW_PASSED   BUILD_PASSED
UNIT_TESTS_PASSED   API_TESTS_PASSED   PLAYWRIGHT_PASSED   AUDITS_PASSED
```

- **Jira mode:** every flag must be truly green. Target stack always has the tooling. Bypass only via literal `SKIP AND CREATE PR` from the user, logged as a warning.
- **Chat-first mode (`MODE=local`):** a gate whose tooling is absent resolves to `SKIPPED (not applicable: <reason>)` — logged, counts as satisfied, never a silent pass. `code-review` always runs.

---

## Mandatory on-disk artifacts before implementation

All three must exist before any code is written (Completion Gate #1):

1. `docs/$KEY/Plan.md` — from `brainstorm`
2. `docs/$KEY/plan-decision-artifact.html` — from `creating-stakeholder-decision-artifacts`
3. `docs/$KEY/tasks.md` — from `create-tasks`

`$KEY` = Jira ticket key (Jira mode) or the derived slug (chat-first mode).

---

## Multi-ticket fan-out

`--all` or ≥2 ticket keys → Step 1 dispatches `parallel-multi-ticket`:

1. Fetch all open tickets + issue links.
2. Build dependency graph, topologically sort into batches.
3. Pre-create one git worktree per ticket (`wt-<KEY>/` on `feature/<KEY>-<slug>`).
4. Dispatch one subagent per ticket in a single message — each runs the full 12-step pipeline in its own worktree.
5. Aggregate, clean up successful worktrees, loop next batch.

Wall-clock per batch = slowest ticket. Concurrency cap = `min(8, cpu_cores - 2)`.

---

## Golden rules

0. **Only `agent-sdlc` skills.** No third-party plugins without explicit user approval.
1. **Skills drive every phase.** Never plan inline or hand-roll tasks.
2. **Branch at brainstorm time.** Cut `feature/$KEY-<slug>` on plan approval, before any code.
3. **Code review is its own gate** — after static checks, before tests. Never skipped, never substituted.
4. **PR gate — all applicable flags green.** `code-review` always runs even in chat-first mode.
5. **Artifacts are normal prose** — `Plan.md`, `tasks.md`, reports, commit messages, PR body, Jira/Confluence. Never caveman.
6. **Never edit CLAUDE.md during a run.**
