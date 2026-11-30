---
description: DEPRECATED v1: use /sdlc <description>. Legacy chat-first story executor.
---
> **DEPRECATED (v2).** Use `/sdlc <free-text feature description>` (chat mode). This legacy command stays runnable until v2 is proven, and is no longer maintained.

# Story Executor (chat-first)

Execute the full `agent-sdlc` SDLC lifecycle from a feature description given **directly
in the conversation** — no Jira ticket required. Runs the same 12-step pipeline as
`/jira-story-executor` (plan → tasks → code → static checks → tests → traceability →
audits → PR → local docs), sourcing its inputs from chat via the `chat-context` skill
instead of the Atlassian MCP.

**Use this when there is no Jira ticket.** If you have a Jira key, use
`/jira-story-executor <KEY>` instead — that path is unchanged.

**This command is an ORCHESTRATOR. It does not do the work itself — it delegates each
phase to the one `agent-sdlc` skill that owns it, in the fixed order below, and only
advances when that skill's output is verified on disk.**

---

## ⛔ COMPULSORY COMPLETION GATES (cannot be skipped)

Every run MUST satisfy ALL of these before it is reported complete:

1. **Artifacts on disk:** `docs/$SLUG/Plan.md` (from `brainstorm`),
   `docs/$SLUG/plan-decision-artifact.html` (from
   `creating-stakeholder-decision-artifacts`, produced right after the plan), AND
   `docs/$SLUG/tasks.md` (from `create-tasks`) all exist before any code is written.
2. **Every phase ran via its skill.** No phase may be hand-rolled inline when an
   `agent-sdlc` skill owns it. Inlining a skill's job is a process failure on par with
   skipping a gate.
3. **Code-review gate:** `code-review` ran AFTER implementation and BEFORE tests; every
   🔴 blocking finding is fixed and `docs/$SLUG/code-review-report.md` exists
   (`CODE_REVIEW_PASSED` is `true`). **`code-review` always runs in chat mode** — it needs
   no project tooling.
4. **Applicable test/check gates green.** For every gate whose tooling is present
   (`CAPABILITIES` from `chat-context`), the flag is `true`. A gate whose tooling is
   **absent** resolves to `SKIPPED (not applicable)` and is treated as satisfied — but the
   skip MUST be logged with its reason. Never mark an absent gate as passed.
5. **Local documentation:** `docs/$SLUG/` holds the full evidence set (Plan, tasks,
   reports, evidence). Confluence publishing is OPTIONAL — only when the user asks.

There is **no** Jira clickable-link gate and **no** Confluence-linked-to-Jira requirement
in chat mode — those are Jira-only.

---

## 🧩 SKILL DELEGATION CONTRACT (non-negotiable)

Same canonical 12-step `agent-sdlc` pipeline as `/jira-story-executor`, with Jira I/O
removed and gate-applicability added. For every step you MUST: **(a) invoke the named
skill, (b) let it do its entire job, (c) verify its declared output exists on disk and its
gate flag is set (or was skipped-with-reason because its tooling is absent), and only then
(d) proceed.**

| # | Phase | Invoke this `agent-sdlc` skill | MUST produce on disk | Gate flag | Chat-mode delta |
|---|-------|-------------------------------|----------------------|-----------|-----------------|
| 1 | Context | `chat-context` | context object + `docs/$SLUG/`, `SLUG` (= `TICKET_KEY`), `CAPABILITIES`, `MODE=local` | — | replaces `jira-context`; no MCP/transitions/labels |
| 2 | Plan | `brainstorm` → `plan-diagram` (→ `ui-mockup` for UI) → `creating-stakeholder-decision-artifacts` | `docs/$SLUG/Plan.md`, `docs/$SLUG/plan-decision-artifact.html`, `USER_DECISIONS`, **feature branch `feature/$SLUG`** | — | in-session approval only; nothing posted to Jira |
| 3 | Task breakdown | `create-tasks` | `docs/$SLUG/tasks.md` | — | `MODE=local` → skips Jira-comment substep |
| 4 | Implement | `implement-code` (→ `supabase-migrations` if schema) | source code, `docs/$SLUG/implementation-report.md` | — | unchanged |
| 5a | Static checks | `parallel-checks` | `docs/$SLUG/parallel-checks-summary.json` | `CHECKS_PASSED` | run only checks whose tooling exists; others `SKIPPED` |
| 5 | Code review | `code-review` | `docs/$SLUG/code-review-report.md` | `CODE_REVIEW_PASSED` | always runs |
| 6-8 | Tests | `parallel-tests` | tier reports + `parallel-test-summary.json`, `docs/$SLUG/evidence/*.png` | `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED` | run only tiers whose runner exists; others `SKIPPED` |
| 8b | UI fidelity | `figma-ui-check` | `figma-checks/reports/*.md` | — | only if a Figma URL is in the description |
| 9 | Traceability | `traceability` | `docs/$SLUG/traceability-report.md` | — | `MODE=local` → writes report, skips Jira post |
| 10 | Audits | `parallel-audits` → `security-check` / `hipaa-check` / `desgin-audit` | `docs/$SLUG/parallel-audits-summary.json` + `docs/$SLUG/security-report.md` | `AUDITS_PASSED` | logical/security review always; tool-based audits when inputs exist |
| 11 | Pull request | *(executor + `gh`)* | PR URL, `feature/$SLUG` pushed | — | no Jira link-back / transition |
| 12 | Documentation | README diff (+ optional `confluence`) | README diff; optional Confluence page | `DOCS_PUBLISHED` (only if Confluence requested) | no Jira comment; Confluence only on request |

### ⛔ Rule 0 — only `agent-sdlc` skills

You MUST NOT invoke any skill outside the `agent-sdlc` plugin without explicit user
approval. `commit` and `pr-review` are `disable-model-invocation: true` — user-invocable
ONLY; the executor commits inline (STEP 8.1) and never auto-invokes them.

---

**Usage:**

```text
/story-executor Build an FAQ page that lists published FAQs, searchable by keyword.
/story-executor      → build from the feature description in the preceding conversation
```

**Natural-language triggers — all of these invoke this executor (when there is no ticket):**

```text
"build <feature>"                         → run the chat-first pipeline
"implement this feature: <description>"   → run the chat-first pipeline
"run the SDLC on this description"        → run the chat-first pipeline
"execute this without a ticket"           → run the chat-first pipeline
```

**⛔ NEVER update `CLAUDE.md` during execution.** Context and decisions belong in session
memory and in `docs/$SLUG/`.

**⛔ Output style — caveman vs. normal prose.** Terminal narration between phases may be
terse; every artifact written for humans (`Plan.md`, `tasks.md`, `*-report.md`, commit
messages, PR title/body) MUST be normal full prose. Test names follow the spec exactly
(`[TC-006][AC-006] …`).

Arguments: `$ARGUMENTS`

---

## STEP 1 — Build Context from Chat  ·  delegates to `chat-context`  *(canonical Step 1 of 12)*

Read `agent-sdlc/skills/chat-context/SKILL.md` completely and run it with `$ARGUMENTS`
(or the preceding conversation) as the description. It will:

- Extract `STORY_TITLE`, `ACCEPTANCE_CRITERIA[]`, and the other context-object fields,
  asking the user for the required ones (title + ≥1 AC) if missing.
- Derive and confirm `SLUG`, set `TICKET_KEY=$SLUG`, and create `docs/$SLUG/`.
- Detect the `CAPABILITIES` map (which linters / type checkers / build / test runners
  exist) and set `MODE=local`.

**Capture the returned context object into the session.** Every downstream step reads from
it. Persist the authoritative branch name now:

```bash
BRANCH="feature/$TICKET_KEY"     # $TICKET_KEY is the confirmed slug
echo "BRANCH = $BRANCH"
```

There is no multi-ticket fan-out in chat mode — one description, one run.

---

## STEP 2 — Plan  ·  delegates to `brainstorm`  *(canonical Step 2 of 12)*

Read `agent-sdlc/skills/brainstorm/SKILL.md` completely and invoke it in **seeded mode**,
seeded with the context object:

> "We are implementing **$STORY_TITLE**. Persona: $STORY_PERSONA. Acceptance criteria:
> $ACCEPTANCE_CRITERIA[]. Run in seeded mode, MODE=local (no Jira). The authoritative
> feature branch is `$BRANCH` — create exactly that branch on approval."

`brainstorm` runs its clarifying-questions pass (store `USER_DECISIONS`), explores the
codebase, produces the plan with `plan-diagram` Mermaid diagrams, and on approval creates
`$BRANCH` and saves `docs/$SLUG/Plan.md`.

For UI work, also invoke `ui-mockup` to produce a pre-implementation preview. Skip for
backend/DB-only work.

### Stakeholder decision artifact (MANDATORY — cannot be skipped)

**After `docs/$SLUG/Plan.md` exists, you MUST produce a stakeholder-facing decision
artifact before requesting approval.** Read
`agent-sdlc/skills/creating-stakeholder-decision-artifacts/SKILL.md` completely and run it,
sourced from `docs/$SLUG/Plan.md` (+ its `plan-diagram` diagrams), `USER_DECISIONS` from
the `brainstorm` clarifying pass, the chat context (title, persona, acceptance criteria),
and the `ui-mockup` output when one exists. Frame it for the approving user: enabled
decision = **approve this implementation plan**. Save the rendered artifact to
`docs/$SLUG/plan-decision-artifact.html` (capture the shareable Artifact link when the
skill publishes one), and follow the skill's gates — this is a real evidence-bound
artifact, not a templated summary.

```bash
test -f docs/$TICKET_KEY/plan-decision-artifact.html \
  || { echo "❌ plan-decision-artifact.html missing — creating-stakeholder-decision-artifacts did not complete"; exit 1; }
```

Then display the plan **and the decision-artifact link** in this conversation and ask for
approval:

> ## 🗳️ Awaiting Your Approval
> Reply here with `APPROVED`, `REJECTED`, or `SUGGESTIONS: [feedback]`.

**⛔ WAIT for the reply.** `APPROVED` → STEP 3. `REJECTED` → re-brainstorm a fresh
approach. `SUGGESTIONS:` → re-brainstorm with the feedback. Nothing is posted to Jira in
either case (there is no ticket).

```bash
git rev-parse --abbrev-ref HEAD          # must print $BRANCH
test -f docs/$TICKET_KEY/Plan.md || { echo "❌ Plan.md missing — brainstorm did not complete"; exit 1; }
```

---

## STEP 3 — Task Breakdown  ·  delegates to `create-tasks`  *(canonical Step 3 of 12)*

Read `agent-sdlc/skills/create-tasks/SKILL.md` completely and run it with the approved
plan and `MODE=local`. It MUST write `docs/$SLUG/tasks.md`. In local mode it skips its
Jira-comment substep; the on-disk `tasks.md` is still mandatory.

```bash
test -f docs/$TICKET_KEY/tasks.md || { echo "❌ tasks.md missing — create-tasks did not complete"; exit 1; }
```

---

## STEP 4 — Implement  ·  delegates to `implement-code`  *(canonical Step 4 of 12)*

Read `agent-sdlc/skills/implement-code/SKILL.md` completely and run it. It reads
`docs/$SLUG/tasks.md`, implements task-by-task with per-task review, and writes
`docs/$SLUG/implementation-report.md`.

If the plan includes DB schema changes, apply them via `supabase-migrations` (STEP 3.1 of
the Jira flow — same rules). Then capture the diff:

```bash
git add -A
CHANGED_FILES=$(git diff --cached --name-only; git diff main...HEAD --name-only 2>/dev/null | sort -u)
echo "$CHANGED_FILES"
```

Set `HAS_PHI=true` if the feature touches protected health information (drives the HIPAA
audit in STEP 7.5).

---

## STEP 5a — Static Checks  ·  delegates to `parallel-checks`  *(static-analysis gate)*

Read `agent-sdlc/skills/parallel-checks/SKILL.md` and run it with `TICKET_KEY`,
`CHANGED_FILES`, `ACCEPTANCE_CRITERIA[]`, and `CAPABILITIES`.

**Gate applicability:** run only the checks whose tooling `CAPABILITIES` reports present
(eslint, tsc, ruff, mypy, prettier, build). For each absent tool, log
`SKIPPED (not applicable: <tool> not configured)` and do not count it against the gate.
The secret scan always runs.

| Flag | True when |
|---|---|
| `CHECKS_PASSED` | every **applicable** check passes AND no secret-scan hit |

- **secret-scan finds anything** → STOP; human review + rotation. Never auto-fix.
- **An applicable check is unfixable** → STOP and ask the user.

---

## STEP 5 — Code Review  ·  delegates to `code-review`  *(canonical Step 5 of 12)*

> Order is fixed: implement → static checks → code review → tests.

Read `agent-sdlc/skills/code-review/SKILL.md` and run it with `TICKET_KEY` set. It reviews
the branch diff against the ACs, categorizes findings (🔴/🟡/🟢), **fixes every 🔴 blocking
finding**, re-runs the compile/lint check, and writes `docs/$SLUG/code-review-report.md`.

```bash
test -f docs/$TICKET_KEY/code-review-report.md || { echo "❌ code-review-report.md missing"; exit 1; }
```

`CODE_REVIEW_PASSED` is true when zero 🔴 findings remain unfixed. This step always runs —
it needs no project tooling. If it changed files, re-capture `CHANGED_FILES`.

---

## STEP 6-8 — Tests  ·  delegates to `parallel-tests`  *(canonical Steps 6-8 of 12)*

Read `agent-sdlc/skills/parallel-tests/SKILL.md` and run it with `TICKET_KEY`,
`TASK_FILES` (= `CHANGED_FILES`), `ACCEPTANCE_CRITERIA[]`, and `CAPABILITIES`.

**Gate applicability:** dispatch only the tiers whose runner exists —
`js_unit`/`pytest` → unit, `api_tests` → API, `playwright` → E2E. For each absent runner,
log `SKIPPED (not applicable: no <runner> in this project)` and treat its flag as
satisfied.

| Flag | Source tier | True when |
|---|---|---|
| `UNIT_TESTS_PASSED` | unit | tier ran and `failed === 0 && skipped === 0`, OR no unit runner exists (`SKIPPED`) |
| `API_TESTS_PASSED`  | api  | tier ran and passed, OR no `api_tests/` (`SKIPPED`) |
| `PLAYWRIGHT_PASSED` | e2e  | tier ran and passed, OR no Playwright config (`SKIPPED`) |

- **Any applicable tier reports failures** → STOP; ask the user to fix that tier or
  skip-and-proceed.
- **If any E2E ran**, bridge its screenshots to `docs/$SLUG/evidence/` (same as the Jira
  flow's STEP 4.1). If E2E was skipped for lack of tooling, note it — no evidence PNGs are
  expected.

If a Figma URL is present in the description, run `figma-ui-check` (STEP 8b).

---

## STEP 9 — Traceability  ·  delegates to `traceability`  *(canonical Step 9 of 12)*

Read `agent-sdlc/skills/traceability/SKILL.md` and run it with `MODE=local`. It builds the
requirement↔AC↔TC matrix and writes `docs/$SLUG/traceability-report.md`. In local mode it
skips the Jira post; the on-disk report is still mandatory. Capture the matrix as
`TRACEABILITY_TABLE`.

```bash
test -f docs/$TICKET_KEY/traceability-report.md || { echo "❌ traceability-report.md missing"; exit 1; }
```

**If the report shows `❌ CHECKS FAILED`** → STOP, fix the gap, re-run until all applicable
ACs are ✅. (ACs whose only verification was a skipped test tier are marked accordingly,
not falsely passed.)

---

## STEP 10 — Audits  ·  delegates to `parallel-audits`  *(canonical Step 10 of 12)*

Read `agent-sdlc/skills/parallel-audits/SKILL.md` and run it with `TICKET_KEY`,
`CHANGED_FILES`, `ACCEPTANCE_CRITERIA[]`, and `HAS_PHI`. The security review runs always;
tool-based passes (design-token, a11y) run when their inputs exist. Ensure the security
subagent writes `docs/$SLUG/security-report.md`.

| Flag | True when |
|---|---|
| `AUDITS_PASSED` | zero P0 across all applicable audits AND (HIPAA skipped OR HIPAA passed) |

**Any P0** → STOP with file:line + remediation. Never auto-fix security/HIPAA P0s.

---

## STEP 11 — Pull Request  *(canonical Step 11 of 12)*

Run the COMPULSORY COMPLETION GATES checklist first.

### 11.0 — PR Gate

**A PR MUST NOT be created unless every applicable gate is green** (absent-tooling gates
count as satisfied only when logged as `SKIPPED (not applicable)`). Build gate applies
only if a build script exists (`CAPABILITIES.build`):

```bash
[ "$HAS_BUILD" = "1" ] && (cd frontend 2>/dev/null && npm run build)   # only if a build exists
```

Check the flags:

```text
CHECKS_PASSED   CODE_REVIEW_PASSED   BUILD_PASSED(or n/a)   UNIT_TESTS_PASSED   API_TESTS_PASSED   PLAYWRIGHT_PASSED   AUDITS_PASSED
```

- **All applicable gates green** → proceed to 11.1.
- **Any applicable gate false/not-run** → STOP. Show the gate table and ask:

> | Decision | Reply with |
> | -------- | ---------- |
> | 🔧 Fix first (recommended) | `FIX` |
> | ⚠️ Skip the gate and create the PR anyway | `SKIP AND CREATE PR` |
> | 🛑 Abort | `ABORT` |

Only the literal `SKIP AND CREATE PR` authorizes a bypass; log it as a warning in the PR
body. A gate that is `SKIPPED (not applicable)` because its tooling is absent needs no such
authorization — it is not a bypass.

### 11.1 — Commit, push, open PR

Never commit: `.env`, `*.key`, `*.pem`, `*.p12`, `node_modules/`, `.next/`, `__pycache__/`.

```bash
git add <changed files> docs/$TICKET_KEY 2>/dev/null
git commit -m "feat($TICKET_KEY): $STORY_TITLE

Story: $STORY_ID (local, no Jira)
Acceptance Criteria: <AC IDs>

Changes:
- <file>: <what changed and why>

Co-Authored-By: Story Executor <sdlc-bot>"

git push -u origin "$BRANCH"
DEFAULT_BRANCH=$(git remote show origin | grep 'HEAD branch' | awk '{print $NF}')
```

Build the PR body from `docs/$SLUG/traceability-report.md`, the test summary (marking
skipped tiers as *not applicable*), and any `docs/$SLUG/evidence/*.png`. Then:

```bash
PR_URL=$(gh pr create --base "$DEFAULT_BRANCH" \
  --title "[$TICKET_KEY] $STORY_TITLE" --body-file /tmp/pr-body.txt)
echo "PR created: $PR_URL"
```

If `gh` is unavailable, fall back to the GitHub REST API (`GITHUB_TOKEN`, `head=$BRANCH`,
`base=$DEFAULT_BRANCH`). Store `PR_URL` for STEP 12. There is no Jira link-back or
transition in chat mode.

---

## STEP 12 — Documentation  *(canonical Step 12 of 12)*

1. **README diff (always).** Update the project README if the feature changes usage,
   setup, or public surface. Apply the diff.
2. **Confluence (optional — only if the user asks).** If the user wants a Confluence
   evidence page, read `agent-sdlc/skills/confluence/SKILL.md` and run it in `MODE=local`
   (standalone page — it embeds the real artifact content but posts no Jira comment and
   creates no Jira backlink). `CONFLUENCE_SPACE_KEY` must be set; if the user did not ask
   for Confluence, skip this entirely and note the skip.

`DOCS_PUBLISHED` is relevant only when Confluence was requested.

---

## STEP 13 — Final Run Summary

```text
════════════════════════════════════════════════════════
  Story Executor (chat-first) — Run Complete
════════════════════════════════════════════════════════

  Feature : FAQ page   (docs/faq-page/)   PR #<n>

  Pipeline: chat-context → brainstorm → create-tasks → implement-code →
    parallel-checks → code-review → parallel-tests → traceability →
    parallel-audits → PR → docs

  Gates:
    Static checks : PASSED
    Code review   : PASSED
    Unit tests    : PASSED (12)
    API tests     : SKIPPED (no api_tests/ in this project)
    Playwright    : PASSED (4)
    Audits        : P0-free ✅

  Next Steps:
    1. Review and merge the PR.
════════════════════════════════════════════════════════
```

Every `SKIPPED` line names its reason so an absent gate never reads as a passed gate.

---

## ERROR HANDLING

### No feature description
→ `chat-context` asks for one and stops. Never invent a feature.

### Missing acceptance criteria
→ `chat-context` asks for at least one AC and stops. The pipeline cannot verify "done"
  without a checkable criterion.

### A gate's tooling is absent
→ Not an error. The gate resolves to `SKIPPED (not applicable)`, is logged with its
  reason, and does not block the PR. Only gates whose tooling IS present can fail.

### The user actually has a Jira ticket
→ Use `/jira-story-executor <KEY>` instead — that path fetches via the Atlassian MCP and
  posts back to Jira. This command is for ticket-free, chat-first work only.

### A required skill output is missing on disk
→ The step is INCOMPLETE. Re-invoke that skill; do not improvise the artifact by hand.
