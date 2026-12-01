> **HISTORICAL (v1).** This describes the old v1 pipeline, which was removed. The current design is in `agent-sdlc/ARCHITECTURE.md`. The files it names are in git tag `v2-before-v1-removal`.

# Chat-First SDLC — Design Spec

**Date:** 2026-08-03
**Status:** Approved (design), pending implementation
**Author:** agent-sdlc maintainers

## Problem

The `agent-sdlc` pipeline currently runs only from a Jira ticket. The
`/jira-story-executor` orchestrator starts by fetching a ticket through the Atlassian
MCP (`jira-context`), and every downstream phase is keyed on `TICKET_KEY`,
`docs/$TICKET_KEY/`, and the structured context object that `jira-context` returns. It
also posts back to Jira (transitions, labels, comments) and links a Confluence evidence
page to the ticket.

Users who do not have — or do not want to use — a Jira ticket cannot run the pipeline.
They want to describe a feature directly in the chat and get the same disciplined flow:
brainstorm → plan → tasks → implement → static checks → code review → tests →
traceability → audits → pull request → local documentation.

## Goal

Add a chat-first entry point that runs the full 12-step pipeline from a description
supplied in the conversation, while leaving the existing Jira path completely unchanged.

## Non-Goals

- No change to `/jira-story-executor` behavior or to the Jira/Atlassian integration.
- No new external service dependency. Chat mode requires no MCP, no tokens, no auth.
- Confluence publishing is not removed; it becomes optional in chat mode.

## Approach

Two new files plus three small, mode-gated edits to existing skills. The design reuses
the existing pipeline verbatim by making the chat-mode context object identical in shape
to the Jira-mode one.

### 1. New command — `agent-sdlc/commands/story-executor.md`

A chat-first orchestrator that mirrors `jira-story-executor` step for step, with the
Jira-specific input and output removed. It passes an explicit `MODE=local` to the skills
that have Jira-coupled substeps so they know to skip them.

Natural-language triggers include: "build X", "implement this feature: …", "run the
SDLC on this description", and an explicit `/story-executor` invocation. The description
may be passed inline as `$ARGUMENTS` or provided in the preceding conversation.

Step mapping relative to `jira-story-executor`:

| Step | Chat-mode behavior |
|------|--------------------|
| 1 — Context | Invoke `chat-context` (not `jira-context`). Builds the context object and `$SLUG` from the chat description. No transitions, labels, or MCP. |
| 2 — Plan | `brainstorm` seeded from the context object. In-session `APPROVED` / `REJECTED` / `SUGGESTIONS:` gate kept. Feature branch `feature/$SLUG`. |
| 3 — Tasks | `create-tasks` writes `docs/$SLUG/tasks.md`. Its Jira-comment substep is skipped in local mode. |
| 4 — Implement | `implement-code` — unchanged. |
| 5a / 5 — Checks + review | `parallel-checks`, `code-review` — unchanged; `CHECKS_PASSED` and `CODE_REVIEW_PASSED` gates kept. |
| 6–8 — Tests | `parallel-tests` — unchanged; `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED` gates kept. |
| 9 — Traceability | `traceability` writes its report to disk. Its Jira-post substep is skipped in local mode. |
| 10 — Audits | `parallel-audits` — unchanged; `AUDITS_PASSED` gate kept. |
| 11 — Pull request | `gh` PR created with all gate flags enforced. The Jira link-back and Jira transition substeps (`jira-story-executor` 8.6 / 8.7) are dropped. |
| 12 — Documentation | README diff always applied. Confluence publish is optional — performed only if the user asks. No Jira comment. |

Every on-disk artifact that the Jira flow produces under `docs/$TICKET_KEY/` is still
produced under `docs/$SLUG/` in chat mode: `Plan.md`, `tasks.md`, `implementation-report.md`,
`parallel-checks-summary.json`, `code-review-report.md`, the test reports and
`parallel-test-summary.json`, `traceability-report.md`, `security-report.md`,
`parallel-audits-summary.json`, and `evidence/*.png`.

### 2. New skill — `agent-sdlc/skills/chat-context/`

The chat-mode replacement for `jira-context`. It produces the identical context object
so that no downstream skill needs to change:

`STORY_TITLE`, `STORY_PERSONA`, `ACCEPTANCE_CRITERIA[]`, `TEST_CASES[]`,
`LINKED_REQUIREMENTS[]`, `CODE_ARTIFACTS[]`, `TICKET_KEY`.

Behavior:

1. Read the feature description from `$ARGUMENTS` or the preceding conversation.
2. Extract what is present; interactively ask the user for what is missing. A one-line
   **title** and **at least one acceptance criterion** are required — if absent, ask for
   them and stop until provided (mirroring the "missing ticket information" stop in
   `jira-context`, but conversational). Persona, test cases, requirement IDs, and target
   files are inferred when present and are optional otherwise.
3. Derive a **slug** from the title (for example `"FAQ page" → faq-page`). Display it and
   let the user confirm or edit it.
4. Set `TICKET_KEY = $SLUG`. Because every downstream skill already keys on `TICKET_KEY`,
   this makes `docs/$SLUG/` and branch `feature/$SLUG` fall out with no renaming anywhere
   else in the codebase.
5. Detect the project's **capability map** — which linters, type checkers, formatters,
   build scripts, and test runners actually exist (by probing for their configs:
   `package.json` scripts, `tsconfig.json`, `.eslintrc*`, `ruff`/`pyproject.toml`,
   `mypy`, `vitest`/`jest` config, `api_tests/`, Playwright config, `pytest`). Store it in
   the context object as `CAPABILITIES`. Each downstream gate consults this map and
   auto-skips (with a logged reason) when its tooling is absent. See
   [Gate Applicability](#gate-applicability--tooling-is-not-assumed).
6. Return the context object into the session and create `docs/$SLUG/` with a README
   header. No MCP calls, no Jira transitions, labels, or comments.

Frontmatter `name: chat-context`, with a trigger-rich description consistent with the
other skills.

### 3. Mode-gated edits to three existing skills

These three skills currently carry COMPULSORY "post to Jira / link in Confluence" rules.
Add a guard so that when invoked in local mode (no Jira context / `MODE=local`), the
Jira- and Confluence-link substeps are skipped, while every on-disk artifact obligation
remains mandatory:

- **`create-tasks`** — still always writes `tasks.md`; skips the Jira-comment substep in
  local mode.
- **`traceability`** — still always writes `traceability-report.md`; skips the Jira post
  in local mode.
- **`confluence`** — in local mode it may run standalone (no Jira comment, no Jira
  backlink) and is invoked only when the user opts into Confluence publishing; otherwise
  it is skipped. Its content-embedding rules are unchanged when it does run.

No other skill changes. `brainstorm`, `implement-code`, `parallel-checks`, `code-review`,
`parallel-tests`, and `parallel-audits` already operate on `$TICKET_KEY` and the context
object and are already documented as usable "directly by the user," so they run unchanged.

## Data Flow

```text
chat description
   │
   ▼
chat-context ──► context object (STORY_TITLE, ACs, …) + SLUG (= TICKET_KEY)
   │                                   │
   │                                   ▼
   └──► docs/$SLUG/ created      brainstorm ──► Plan.md + feature/$SLUG branch
                                       │
                                       ▼
                                 create-tasks ──► tasks.md   (no Jira comment)
                                       │
                                       ▼
                                 implement-code ──► source + implementation-report.md
                                       │
                            parallel-checks ─► code-review ─► parallel-tests
                                       │
                                 traceability ──► traceability-report.md (no Jira post)
                                       │
                                 parallel-audits ──► audits summary + security-report.md
                                       │
                                       ▼
                                 gh PR  (no Jira link/transition)
                                       │
                                       ▼
                        README diff  (+ optional Confluence, on request)
```

## Gates Preserved

The quality gates carry over: `CHECKS_PASSED`, `CODE_REVIEW_PASSED`, `UNIT_TESTS_PASSED`,
`API_TESTS_PASSED`, `PLAYWRIGHT_PASSED`, `AUDITS_PASSED`, the build gate, and the
in-session plan-approval gate. The only gates dropped are the ones that are intrinsically
Jira/Confluence-specific: the Jira clickable-link gate and the Confluence
evidence-page-linked-to-Jira requirement.

## Gate Applicability — tooling is not assumed

The Jira flow targets one known stack (Next.js frontend, FastAPI backend, Vitest / Jest /
Playwright / pytest, ruff / eslint / mypy / tsc). Chat mode runs on **arbitrary
projects**, which may have none of that tooling. Therefore each check/test/audit gate is
**enforced only when its tooling or config is actually present**; when it is absent the
step is **auto-skipped with a logged, one-line reason** — it is neither a hard block nor a
silent pass.

Applicability is detected, not guessed:

| Gate | Enforced only when detected | If absent |
|------|-----------------------------|-----------|
| `CHECKS_PASSED` (lint / typecheck / format) | a matching linter/type config exists (`eslint`, `ruff`, `tsc`/`tsconfig.json`, `prettier`, `mypy`) | skip that check; do not fail the run |
| Build gate | a build script exists (e.g. `package.json` `build`) | skip |
| `UNIT_TESTS_PASSED` | a unit-test config/runner exists (`vitest`, `jest`, `pytest`) | skip tier |
| `API_TESTS_PASSED` | an API-test suite exists (`api_tests/`) | skip tier |
| `PLAYWRIGHT_PASSED` | a Playwright config/suite exists | skip tier |
| `AUDITS_PASSED` | always run the logical/security review; tool-based audits (design-token, a11y) run only when their inputs exist | run what applies |

Rules:

1. **Detect before enforce.** `chat-context` records a lightweight capability map
   (which runners/configs exist), and each phase consults it. A gate for absent tooling
   resolves to `SKIPPED (not applicable: <reason>)`, and the PR gate treats a documented
   `SKIPPED` the same as a pass — no `SKIP AND CREATE PR` prompt needed.
2. **No silent truncation.** Every skip is logged with its reason in the terminal and in
   the run summary, so an absent gate never reads as a passed gate.
3. **`code-review` always runs.** Logical code review needs no project tooling, so it is
   never skipped — it is the one gate guaranteed in chat mode.
4. **The Jira flow is unaffected.** It continues to assume and require its known stack;
   this applicability logic lives in `story-executor` / `chat-context` only.

## Error Handling

- **Missing title or acceptance criteria** — `chat-context` asks for them and stops until
  provided. It never fabricates acceptance criteria.
- **Slug collision** with an existing `docs/<slug>/` — `chat-context` warns and offers to
  reuse, append a suffix, or choose a new slug.
- **A downstream skill still expects Jira** — the command passes `MODE=local`; the three
  edited skills honor it. Any skill that has no Jira coupling ignores the flag.
- **Gate failure** — identical to the Jira flow: stop, report which gate is unmet, offer
  fix / `SKIP AND CREATE PR` / abort.

## Testing / Verification

Because these are Claude Code command and skill definitions (Markdown), verification is by
dry run:

1. Invoke `/story-executor` with a small sample description and confirm `chat-context`
   produces the context object, a confirmed slug, and `docs/$SLUG/`.
2. Confirm `brainstorm` runs seeded, the plan-approval gate fires in-session, and
   `feature/$SLUG` is created.
3. Confirm `create-tasks` and `traceability` write their artifacts without attempting any
   Jira call in local mode.
4. Confirm the Jira path is untouched: `/jira-story-executor` still fetches, transitions,
   labels, posts comments, and links Confluence exactly as before.

## Files Touched

| File | Change |
|------|--------|
| `agent-sdlc/commands/story-executor.md` | New — chat-first orchestrator |
| `agent-sdlc/skills/chat-context/SKILL.md` | New — chat-mode context builder |
| `agent-sdlc/skills/create-tasks/SKILL.md` | Edit — skip Jira comment in local mode |
| `agent-sdlc/skills/traceability/SKILL.md` | Edit — skip Jira post in local mode |
| `agent-sdlc/skills/confluence/SKILL.md` | Edit — allow standalone / optional in local mode |
| `CLAUDE.md` | Optional follow-up — document the chat-first entry point |
