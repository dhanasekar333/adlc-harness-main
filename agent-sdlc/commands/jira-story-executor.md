---
description: DEPRECATED v1: use /sdlc <KEY>. Legacy Jira story executor.
---
> **DEPRECATED (v2).** Use `/sdlc <KEY>` (or `/sdlc --all`, `/sdlc <KEY1> <KEY2>`). This legacy command stays runnable until v2 is proven, and is no longer maintained.

# Jira Story Executor

Execute the full SDLC lifecycle for one or more Jira tickets — from ticket fetch
through planning, task breakdown, code generation, static checks, parallel tests,
traceability, audits, PR creation, and Confluence evidence. Uses the Atlassian MCP
(mcp.atlassian.com) for all Jira/Confluence operations. No curl, no API tokens, no
manual auth setup required.

**This command is an ORCHESTRATOR. It does not do the work itself — it delegates each
phase to the one `agent-sdlc` skill that owns it, in the fixed order below, and only
advances when that skill's output is verified on disk.** See the
[Skill Delegation Contract](#-skill-delegation-contract-non-negotiable).

---

## ⛔ COMPULSORY COMPLETION GATES (cannot be skipped)

Every story execution MUST satisfy ALL of these before it is reported complete:

1. **Artifacts on disk:** `docs/$TICKET_KEY/Plan.md` (from `brainstorm`),
   `docs/$TICKET_KEY/plan-decision-artifact.html` (from
   `creating-stakeholder-decision-artifacts`, produced right after the plan), AND
   `docs/$TICKET_KEY/tasks.md` (from `create-tasks`) all exist before any code is written.
2. **Every phase ran via its skill.** No phase may be hand-rolled inline when an
   `agent-sdlc` skill owns it (see the Delegation Contract). Inlining a skill's job is a
   process failure on par with skipping a gate.
3. **Code-review gate:** `code-review` ran AFTER implementation and BEFORE tests; every
   🔴 blocking finding is fixed and `docs/$TICKET_KEY/code-review-report.md` exists
   (`CODE_REVIEW_PASSED` is `true`).
4. **Test gate:** `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED` are all
   `true` (or explicitly skipped with a documented blocker + user `SKIP AND CREATE PR`).
5. **Audit gate:** `AUDITS_PASSED` is `true` (zero P0 across security/design/a11y/HIPAA).
6. **Confluence evidence:** a page is published to `CONFLUENCE_SPACE_KEY` (never guessed)
   and the `confluence` skill's CHECK 1–4 all pass.
7. **Clickable links:** the final Jira comment contains ADF `link` marks to BOTH the PR
   and the Confluence page. Bare plain-text URLs are forbidden; a comment that omits
   either link is a failure.
8. **Cross-project link hygiene:** no issue links to other projects' boards; never write
   bare `LETTERS-NUMBER` tokens (e.g. `AC-1`) in Jira text (use `Criterion 1`). Audit
   `issuelinks` and remove any whose key prefix ≠ `JIRA_PROJECT_KEY`.

---

## 🧩 SKILL DELEGATION CONTRACT (non-negotiable)

This command maps 1:1 onto the **canonical 12-step `agent-sdlc` pipeline** (the same
"Step N of 12" chain stamped in each skill's *Next Step* footer). For every step you
MUST: **(a) invoke the named skill, (b) let that skill do its entire job, (c) verify the
skill's declared output exists on disk and its gate flag is set, and only then (d)
proceed to the next step.** If a skill's output or flag is missing, the step is
INCOMPLETE — do not advance, do not improvise the work yourself.

| # | Phase | Invoke this `agent-sdlc` skill | Reads | MUST produce on disk | Gate flag | HARD STOP if |
|---|-------|-------------------------------|-------|----------------------|-----------|--------------|
| 1 | Fetch + ticket state | `jira-context` | `$ARGUMENTS`, `.env` | context object; ticket → *In Progress*, assigned, label `claude-assigned` | — | required fields missing |
| 2 | Plan | `brainstorm` → `plan-diagram` (→ `ui-mockup` for UI) → `creating-stakeholder-decision-artifacts` | context object | `docs/$KEY/Plan.md`, `docs/$KEY/plan-decision-artifact.html`, `USER_DECISIONS`, **feature branch** | — | user does not `APPROVED` |
| 3 | Task breakdown | `create-tasks` | `Plan.md` | `docs/$KEY/tasks.md` | — | `tasks.md` absent |
| 4 | Implement | `implement-code` (→ `supabase-migrations` if schema changes) | `tasks.md`, context | source code, `docs/$KEY/implementation-report.md` | — | any AC unsatisfied / compile fails |
| 5a | Static-analysis gate | `parallel-checks` | `CHANGED_FILES` | `docs/$KEY/parallel-checks-summary.json` | `CHECKS_PASSED` | secret-scan hit / unfixable finding |
| 5 | Code review | `code-review` | diff + `tasks.md` ACs | `docs/$KEY/code-review-report.md` | `CODE_REVIEW_PASSED` | any 🔴 blocking finding unfixed |
| 6-8 | Tests (unit · API · E2E) | `parallel-tests` | `CHANGED_FILES`, ACs | `unit-test-report.md`, `api-test-report.md`, `e2e-report.md`, `parallel-test-summary.json`, **`docs/$KEY/evidence/*.png`** | `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED` | any tier failed/skipped |
| 8b | UI fidelity (UI + Figma only) | `figma-ui-check` | Figma URL + route | `figma-checks/reports/*.md` | — | unresolved design deltas |
| 9 | Traceability | `traceability` | all test reports, ACs | `docs/$KEY/traceability-report.md` | — | report = `❌ CHECKS FAILED` |
| 10 | Audits | `parallel-audits` → `security-check` / `hipaa-check` / `desgin-audit` | `CHANGED_FILES`, `HAS_PHI` | `docs/$KEY/parallel-audits-summary.json` **+ `docs/$KEY/security-report.md`** | `AUDITS_PASSED` | any P0 finding |
| 11 | Pull request | *(executor + `gh`)* | all gate flags | PR URL, `BRANCH` pushed | — | any test flag false without explicit `SKIP AND CREATE PR` |
| 12 | Documentation | `parallel-docs` → `confluence` | Plan, tasks, summaries, traceability, evidence, `PR_URL` | Confluence page, Jira comment, README diff | `DOCS_PUBLISHED` | `confluence` CHECK 3 (clickable links) fails |

**Multi-ticket fan-out:** step 1 also drives `parallel-multi-ticket` (worktree isolation)
when `$ARGUMENTS` names >1 ticket or `--all`. Each worktree subagent runs steps 1→12 above.

**Companion skills (auto-load — do not invoke by hand):** `component-architecture` and
`layout-architecture` fire automatically on every frontend write inside `implement-code`,
`parallel-checks`, and `parallel-audits`. You never call them directly; just ensure the
skills that load them actually run.

### ⛔ Rule 0 — only `agent-sdlc` skills, and respect invocation flags

- You MUST NOT invoke any skill outside the `agent-sdlc` plugin (the skills named in this
  contract) without explicit user approval first. If a phase seems to need a non-`agent-sdlc`
  skill, STOP and ask.
- **`commit` and `pr-review` are `disable-model-invocation: true` — user-invocable ONLY.**
  Never auto-invoke them from this flow. The executor commits inline (STEP 8.1); a human
  may run `/commit` or `/pr-review` manually if they choose. Do not call them as steps.

---

**Usage:**

```text
/jira-story-executor                     → Process next unprocessed ticket (lowest number)
/jira-story-executor PROJ-8              → Process specific ticket by Jira key
/jira-story-executor 8                   → Shorthand — resolves to $JIRA_PROJECT_KEY-8
/jira-story-executor PROJ-11 PROJ-12     → Multiple specific tickets in parallel (parallel-multi-ticket)
/jira-story-executor --all               → All open tickets in ascending order (parallel-multi-ticket)
/jira-story-executor --dry-run           → Show the plan without making changes
```

> **Multi-ticket mode:** when `$ARGUMENTS` contains more than one ticket key (or `--all`),
> STEP 1.5 dispatches one subagent per ticket via `parallel-multi-ticket` (worktree
> isolation). Single-ticket invocations (e.g. `PROJ-8` or `8`) run the sequential flow.

**Natural-language triggers — all of these invoke this executor:**

```text
"execute ticket 8"              → process PROJ-8
"work on CR-6"                  → process CR-6
"implement the next ticket"     → process next unprocessed
"execute stories 11 and 12"     → parallel-multi-ticket on PROJ-11 + PROJ-12
"process all tickets"           → --all mode (parallel-multi-ticket)
"dry run for CR-5"              → --dry-run mode
"brainstorm CR-6" / "plan CR-6" → brainstorm seeded mode for that ticket
"publish docs for CR-5"         → confluence skill for that ticket
```

**⛔ NEVER update `CLAUDE.md` after a commit or during execution.**
Context and decisions belong in session memory and in Confluence. `CLAUDE.md` is a static
conventions file — it documents patterns, not run history.

**⛔ Output style — caveman vs. normal prose.**
Caveman mode (terse, fragment-style) is fine for terminal narration between phases, but
every artifact written for human readers MUST be normal full prose:

| Artifact | Style |
|---|---|
| Terminal narration (what you print between steps) | caveman OK |
| `docs/$TICKET_KEY/Plan.md` · `tasks.md` · `*-report.md` · `*-summary.json` | normal prose |
| Git commit messages · PR title + body | normal prose |
| Jira comments (any phase) · Confluence page body | normal prose |
| Test names (`[TC-006][AC-006] …`) | exactly as spec'd — no terseness |

A caveman-style commit message or PR body is a defect, same severity as a missing gate.

Arguments: `$ARGUMENTS`

---

## CONFIGURATION — Load from .env

The `jira-context` skill (STEP 1) loads and validates `JIRA_*` config and verifies the
Atlassian MCP. You do not duplicate that here. The only values this orchestrator reads
directly later are the Confluence ones consumed by STEP 12:

```bash
if [ -f .env ]; then
  export $(grep -E '^(JIRA_(PROJECT_KEY|SPACE_URL)|CONFLUENCE_(SPACE_KEY|TOKEN|USER_EMAIL))=' .env | xargs)
fi
echo "JIRA_PROJECT_KEY     = ${JIRA_PROJECT_KEY:-❌ NOT SET}"
echo "JIRA_SPACE_URL       = ${JIRA_SPACE_URL:-❌ NOT SET}"
echo "CONFLUENCE_SPACE_KEY = ${CONFLUENCE_SPACE_KEY:-❌ NOT SET}"
```

Required `.env` entries (never commit to git):

```bash
JIRA_PROJECT_KEY=ICSCP                                    # project key prefix
JIRA_SPACE_URL=https://your-org.atlassian.net             # base site URL
CONFLUENCE_SPACE_KEY=INDIAN                               # Confluence space for evidence pages
CONFLUENCE_TOKEN=<atlassian-api-token>                    # for screenshot uploads + link verification
CONFLUENCE_USER_EMAIL=<atlassian-account-email>           # Basic-auth email for the token
```

If any are missing, the owning skill stops and asks the user — do not guess or hardcode.

---

## STEP 1 — Fetch Ticket(s) and Set Ticket State  ·  delegates to `jira-context`

> **Canonical Step 1 of 12.** Do NOT hand-roll MCP fetch/extract/validate/assign/
> transition/label calls here — `jira-context` owns all of that.

### 1.1 — Resolve ticket key(s) from `$ARGUMENTS`

Normalize the user's input to a list of full Jira issue keys (uppercase; bare number →
prefix with `JIRA_PROJECT_KEY`):

```text
"execute ticket 8" / "8"        → ["ICSCP-8"]
"icscp-8" / "ICSCP-8"           → ["ICSCP-8"]
"ICSCP-11 ICSCP-12" / "11 12"   → ["ICSCP-11", "ICSCP-12"]
"--all"                         → []   (fetch all open tickets)
"--dry-run"                     → []   (mode flag, not a key)
empty                           → []   (find next unprocessed ticket)
```

Store the resolved keys as `TARGET_TICKETS`.

- **`len(TARGET_TICKETS) >= 2`** or **`--all`** → go to **STEP 1.5** (`parallel-multi-ticket`).
- **`len(TARGET_TICKETS) == 1`** → set `TICKET_KEY` and continue the sequential flow.
- **empty + `--dry-run`** → fetch one ticket via `jira-context --dry-run`, print the plan,
  and STOP (no changes).
- **empty** → let `jira-context` pick the lowest-numbered unprocessed ticket.

### 1.2 — Invoke the `jira-context` skill

Read `agent-sdlc/skills/jira-context/SKILL.md` completely and run it with the resolved
argument (a key, `--all`, `--dry-run`, or empty). It will:

- Load `.env`, verify the Atlassian MCP (`atlassianUserInfo`), resolve `CLOUD_ID`.
- Resolve the ticket key and fetch full detail (`getJiraIssue` + subtasks + remote links).
- Extract and return the **context object**: `TICKET_KEY`, `TICKET_URL`, `CLOUD_ID`,
  `STORY_ID`, `STORY_TITLE`, `STORY_PERSONA`, `STORY_PRIORITY`, `ISSUE_TYPE`,
  `LINKED_REQUIREMENTS[]`, `ACCEPTANCE_CRITERIA[]`, `TEST_CASES[]`, `CODE_ARTIFACTS[]`,
  `REMOTE_LINKS[]`, `API_SPECS[]`, `CURRENT_USER_ACCOUNT_ID`.
- Validate required fields (`STORY_ID`, `STORY_TITLE`, ≥1 AC) — if any are missing it
  posts a "missing ticket information" comment and STOPS. Honor that stop.
- Audit `issuelinks` for cross-project links and offer to remove them (hygiene rule).
- Transition the ticket to *In Progress*, assign it to `CURRENT_USER_ACCOUNT_ID`, and add
  the `claude-assigned` label (its STEP 5.6).

**Capture the returned context object into the session.** Every downstream step reads
from it — never re-fetch the ticket yourself.

Create the docs directory immediately:

```bash
mkdir -p docs/$TICKET_KEY
echo "# $TICKET_KEY — $STORY_TITLE" > docs/$TICKET_KEY/README.md
```

### 1.3 — Determine a feature-branch name (authoritative)

Derive the branch name now so `brainstorm` (STEP 2) creates the correct branch. This value
is authoritative for the whole run:

```bash
SLUG=$(echo "$STORY_TITLE" | tr '[:upper:]' '[:lower:]' \
        | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -d- -f1-5)
BRANCH="feature/$TICKET_KEY-$SLUG"     # e.g. feature/ICSCP-51-faq-page  (matches repo convention + CLAUDE.md rule #2)
echo "BRANCH = $BRANCH"
```

> **Branch convention is `feature/$TICKET_KEY-<slug>`** — not the legacy `feat/$TICKET_KEY`.
> All recent branches/PRs use it (`feature/ICSCP-66-post-camp-report-generation`) and
> CLAUDE.md rule #2 mandates it.

### 1.5 — Multi-ticket processing (parallel when eligible)

For `--all` or ≥2 keys, invoke `agent-sdlc/skills/parallel-multi-ticket/SKILL.md`. It:

1. Fetches all open tickets (incl. `issuelinks` for dependency detection).
2. Builds a dependency graph and topologically sorts into batches.
3. Pre-creates a git worktree per ticket (`<repo-parent>/wt-<KEY>/` on
   `feature/<KEY>-<slug>`).
4. Dispatches one subagent per ticket in **one message** — each runs the full per-ticket
   pipeline (steps 1→12 of the Delegation Contract) in its own worktree.
5. Aggregates batch results, cleans up successful worktrees, loops on the next batch.
6. Writes `docs/parallel-multi-ticket-report.md`.

Wall-clock per batch = slowest ticket. Concurrency cap = `min(8, cpu_cores - 2)`.

**Fallback to sequential:** if `parallel-multi-ticket` cannot dispatch (Agent tool
unavailable, worktrees unsupported, dependency cycle), process each ticket in
`TARGET_TICKETS` one at a time, executing steps 1→12 fully before the next. Report the
fallback.

---

## PHASE DETECTION — Plan vs. Implement

**Primary path — in-session approval (same Claude CLI conversation):**
If this is a fresh run with no prior approval stored, proceed to **PHASE 1** to generate
and display the plan, then ask the user for approval directly in Claude CLI. Do NOT stop
and tell the user to re-run.

**Fallback path — re-run detection (re-run in a new session):**
If the user re-ran `/jira-story-executor TICKET_KEY` in a new session, fetch the ticket
comments (via the context already loaded by `jira-context`) and look at the most recent
human comment (exclude bot authors; strip any leading `@claude`):

- `^APPROVED` → skip to **PHASE 3: APPROVED IMPLEMENTATION**
- `^REJECTED` → **PHASE 2 — REJECTED**
- `^SUGGESTIONS:` → **PHASE 2 — SUGGESTIONS**
- A plan comment but no decision → re-display the plan summary and ask for approval here
- No plan comment → continue to **PHASE 1**

---

## PHASE 1 — Create Implementation Plan

### Plan Step 1: Context is already loaded

All story context (`STORY_TITLE`, `STORY_PERSONA`, `ACCEPTANCE_CRITERIA[]`,
`LINKED_REQUIREMENTS[]`, `TEST_CASES[]`, `CODE_ARTIFACTS[]`, `REMOTE_LINKS[]`) came from
the `jira-context` context object in STEP 1. **Do not re-fetch the ticket and do not
re-transition/assign it** — `jira-context` already did that. If any code-artifact paths
in `CODE_ARTIFACTS[]` exist, read them fully before planning.

### Plan Step 2: Validate the `plan-diagram` skill is present

```bash
SKILL_FILE="agent-sdlc/skills/plan-diagram/SKILL.md"
[ -f "$SKILL_FILE" ] || { echo "❌ ERROR: missing $SKILL_FILE"; exit 1; }
echo "✅ plan-diagram skill present"
```

`brainstorm` reads `plan-diagram` itself (its Step 4) — this is only a presence check.

### Plan Step 3: Brainstorm the feature  ·  delegates to `brainstorm`  *(canonical Step 2 of 12)*

Read `agent-sdlc/skills/brainstorm/SKILL.md` completely and invoke it in **seeded mode**.
Seed it with:

> "We are implementing **$STORY_TITLE** ($TICKET_KEY). Persona: $STORY_PERSONA.
> Acceptance criteria: $ACCEPTANCE_CRITERIA[]. Run in seeded mode. The authoritative
> feature branch for this ticket is `$BRANCH` — create exactly that branch on approval."

`brainstorm` will:

- Run its mandatory Phase A/B clarifying-questions pass and store `USER_DECISIONS`
  (forward this verbatim to STEP 12 — it is required by `confluence`).
- Explore the codebase; for UI tickets it shapes the UX (STEP 3b below makes the visual
  preview explicit).
- Produce the implementation plan and append `plan-diagram` Mermaid diagrams.
- On approval, **create the feature branch and save `docs/$TICKET_KEY/Plan.md`.**

After it returns, verify the branch and the plan artifact, migrating any legacy name:

```bash
git rev-parse --verify "$BRANCH" >/dev/null 2>&1 \
  || git branch -m "feat/$TICKET_KEY" "$BRANCH" 2>/dev/null \
  || git checkout -b "$BRANCH"
git rev-parse --abbrev-ref HEAD          # must print $BRANCH
test -f docs/$TICKET_KEY/Plan.md || { echo "❌ Plan.md missing — brainstorm did not complete"; exit 1; }
```

### Plan Step 3b: UI visual preview (UI tickets only)  ·  delegates to `ui-mockup`

**If the ticket ships any user-visible UI** (pages, components, forms, dashboards) and a
pre-implementation preview has not already been produced by `brainstorm`, invoke
`agent-sdlc/skills/ui-mockup/SKILL.md` with the story context. It produces a rendered,
shareable HTML mockup (`docs/$TICKET_KEY/ui-mockup.html` + an Artifact link) so the
persona can approve the direction before code is written. Skip for backend/DB-only tickets.

> This is a *visualization*, not the app. It is distinct from `plan-diagram` (flow
> diagrams) and `figma-ui-check` (post-build QA).

### Plan Step 3c: Stakeholder decision artifact  ·  delegates to `creating-stakeholder-decision-artifacts`  *(MANDATORY — cannot be skipped)*

**After `Plan.md` exists (Plan Step 3), you MUST produce a stakeholder-facing decision
artifact before requesting approval.** This turns the plan into an evidence-bound decision
story the reviewer can act on — it is the artifact they review to approve, reject, or
suggest changes.

Read `agent-sdlc/skills/creating-stakeholder-decision-artifacts/SKILL.md` completely and
run it, sourced from:

- `docs/$TICKET_KEY/Plan.md` (the plan and its `plan-diagram` diagrams),
- `USER_DECISIONS` from the `brainstorm` clarifying pass,
- the ticket context (title, persona, acceptance criteria),
- the `ui-mockup` output when one exists.

Frame it for the approving stakeholder: enabled decision = **approve this implementation
plan**. Save the rendered artifact to `docs/$TICKET_KEY/plan-decision-artifact.html` and,
when the skill publishes an Artifact, capture the shareable link. Follow the skill's gates
(human-authorship, anti-slop, browser verification) — this is a real artifact, not a
templated summary.

```bash
test -f docs/$TICKET_KEY/plan-decision-artifact.html \
  || { echo "❌ plan-decision-artifact.html missing — creating-stakeholder-decision-artifacts did not complete"; exit 1; }
```

> This is distinct from `ui-mockup` (what the UI looks like) and `plan-diagram` (flow
> diagrams). The decision artifact is the *why/what/trade-offs* story that enables the
> approval decision. Include its link in the approval prompt (Plan Step 5).

### Plan Step 4: Break the plan into tasks  ·  delegates to `create-tasks`  *(canonical Step 3 of 12 — DO NOT SKIP)*

Read `agent-sdlc/skills/create-tasks/SKILL.md` completely and run it with the approved
plan as input and `TICKET_KEY` set. It MUST write `docs/$TICKET_KEY/tasks.md` (phased,
actionable task breakdown). `implement-code` hard-stops without this file, and Completion
Gate #1 requires it.

```bash
test -f docs/$TICKET_KEY/tasks.md || { echo "❌ tasks.md missing — create-tasks did not complete"; exit 1; }
```

> ⚠️ Historically this step was missing and `tasks.md` never got created. It is now
> mandatory and gated. Never proceed to implementation without it.

### Plan Step 5: Label and request approval

Add the `claude-plan-ready` label:

```yaml
Tool: mcp__claude_ai_Atlassian__editJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
  update:
    labels: [{"add": "claude-plan-ready"}]
```

Display the complete plan (feature summary, files table, steps, testing plan, complexity,
diagrams, the **stakeholder decision artifact link** from Plan Step 3c, and — for UI
tickets — the mockup link) directly in this conversation, then output exactly:

---

> ## 🗳️ Awaiting Your Approval
>
> Review the implementation plan above and reply right here with one of:
>
> | Decision | Reply with |
> | ---------- | ----------- |
> | ✅ Approve — go ahead | `APPROVED` |
> | ❌ Reject — try a different approach | `REJECTED` |
> | 💡 Suggest specific changes | `SUGGESTIONS: [your feedback]` |
>
> **No need to go to Jira or re-run the command.** Reply in this conversation and
> Claude will proceed immediately.

---

**⛔ WAIT for the user's reply before continuing.** Do not write code, switch branches, or
take any implementation action until the user replies `APPROVED`, `REJECTED`, or
`SUGGESTIONS:`. Then post the decision to Jira (brief acknowledgement only — the full plan
lives in Confluence, never as a Jira comment):


Route: `APPROVED` → **PHASE 3**; `REJECTED` → **PHASE 2 — REJECTED**;
`SUGGESTIONS:` → **PHASE 2 — SUGGESTIONS**.

---

## PHASE 2 — Handle Decision

### REJECTED: Fresh Approach

Re-invoke `brainstorm` (seeded mode) to produce a fundamentally different plan — different
files, architecture, or data flow. `brainstorm` re-saves `Plan.md` and re-runs
`create-tasks` is required again afterward (re-run Plan Step 4). Display the new plan and
ask for approval (same prompt as Plan Step 5). **Do NOT post the full plan to Jira** —
plans belong in Confluence. **WAIT for the reply.**

### SUGGESTIONS: Revise Plan

Re-invoke `brainstorm` with the suggestion text (everything after `SUGGESTIONS:`) to
revise `Plan.md`, then re-run `create-tasks` (Plan Step 4). Display the revised plan and
ask for approval (same prompt). **Do NOT post the full plan to Jira.** **WAIT for the reply.**

---

## PHASE 3 — APPROVED IMPLEMENTATION

Implementation approved , move on to the next step (i.e., STEP 2)

---

## STEP 2 — Verify Feature Branch and Load Context

### 2.1 — Confirm the branch (created by `brainstorm`, not here)

The feature branch `$BRANCH` was already created by `brainstorm` at plan approval (Plan
Step 3). Do NOT create a second branch with a different name. Just confirm you are on it:

```bash
git rev-parse --abbrev-ref HEAD          # must equal $BRANCH
git checkout "$BRANCH" 2>/dev/null || true
```


### 2.2 — Load full context (already in session)

Use the `jira-context` context object from STEP 1 (`STORY_PERSONA`, `STORY_TITLE`,
`STORY_PRIORITY`, `LINKED_REQUIREMENTS[]`, `ACCEPTANCE_CRITERIA[]`, `TEST_CASES[]`,
`CODE_ARTIFACTS[]`, `REMOTE_LINKS[]`, `API_SPECS[]`). If any remote link points to an
OpenAPI/Swagger spec, read it now. Read any existing files named in `CODE_ARTIFACTS[]`
before writing.

---

## STEP 3 — Implement Code  ·  delegates to `implement-code`  *(canonical Step 4 of 12)*

Read `agent-sdlc/skills/implement-code/SKILL.md` completely and run it.

It reads `docs/$TICKET_KEY/tasks.md`, loads frontend/backend standards (and auto-loads
`component-architecture` + `layout-architecture` on UI writes), implements task-by-task
with per-task review, verifies TypeScript/lint compilation, checks AC/FR coverage, and
writes `docs/$TICKET_KEY/implementation-report.md`. It returns the files changed and ACs
satisfied.

```bash
test -f docs/$TICKET_KEY/implementation-report.md || echo "⚠️ implementation-report.md missing — implement-code may not have completed"
```

### 3.1 — Database schema changes  ·  delegates to `supabase-migrations`

**If the approved plan includes any database schema change** (new table, column, RLS
policy, index, function), the migration MUST be applied via
`agent-sdlc/skills/supabase-migrations/SKILL.md`, not hand-written SQL run ad hoc. It:

- Authors `supabase/migrations/NNN_<name>.sql` (zero-padded sequential prefix), enables RLS
  on every new table, and applies **local first (`db reset`), then remote (`db push`,
  gated on explicit user `APPLY`)** — both targets, per CLAUDE.md conventions.
- Re-runs `get_advisors` after apply and regenerates
  `frontend/src/lib/database.types.ts`.

Skip this step only when the plan touches no schema. Never push a remote migration without
the user's explicit `APPLY`.

### 3.2 — Capture the diff for downstream steps

```bash
git add -A
CHANGED_FILES=$(git diff --cached --name-only; git diff main...HEAD --name-only 2>/dev/null | sort -u)
echo "$CHANGED_FILES"
```

`CHANGED_FILES` feeds STEP 3.5, STEP 4, and STEP 7.5. Also set `HAS_PHI=true` if the
feature touches protected health information (drives the HIPAA audit in STEP 7.5).

---

## STEP 3.5 — Run All Static Checks in Parallel  ·  delegates to `parallel-checks`  *(static-analysis gate — runs just before the canonical Step 5 code review)*

Read `agent-sdlc/skills/parallel-checks/SKILL.md` completely and run it with `TICKET_KEY`,
`CHANGED_FILES`, and `ACCEPTANCE_CRITERIA[]`.

It detects applicable checks from `CHANGED_FILES`, then dispatches subagents concurrently
in a single Agent batch — backend lint (ruff), frontend lint (eslint), backend typecheck
(mypy), frontend typecheck (tsc), format check, secret scan, design audit + architecture
compliance (UI only). It aggregates into `docs/$TICKET_KEY/parallel-checks-summary.json`
and sets `CHECKS_PASSED`.

```bash
test -f docs/$TICKET_KEY/parallel-checks-summary.json || echo "⚠️ parallel-checks did not write its summary"
```

| Flag | True when |
|---|---|
| `CHECKS_PASSED` | every applicable check has zero failures and no unfixable findings AND no secret-scan hit |

- **secret-scan finds anything** → STOP. Surface it; secrets need human review + rotation.
  Do not auto-fix.
- **Any other check unfixable** → STOP. Report which check failed; ask the user to fix in
  isolation or skip-and-proceed.

> **Fallback to sequential:** if `parallel-checks` cannot dispatch, run the checks
> sequentially (`ruff` / `eslint` / `mypy` / `tsc` / `prettier --check` / `gitleaks`) and
> report the fallback. Do NOT substitute `code-review` here — the logical code review is
> its own mandatory step (STEP 3.6 below), not a fallback for static analysis.

---

## STEP 3.6 — Code Review  ·  delegates to `code-review`  *(canonical Step 5 of 12)*

> **Order is fixed: implement → static checks → code review → tests.** Once `parallel-checks`
> (STEP 3.5) is green, a structured logical review MUST run BEFORE any test tier. Static
> analysis catches lint/type/secret issues; this step catches correctness, security, and
> convention bugs the linters cannot see. Never jump straight from implementation to tests.

Read `agent-sdlc/skills/code-review/SKILL.md` completely and run it with `TICKET_KEY` set
(it reviews the branch diff and the ACs from `docs/$TICKET_KEY/tasks.md`).

It gathers the changed files, runs a structured review focused on correctness, security,
project conventions (`nextjs-template` / `python-template`), and structural compliance
(`component-architecture` + `layout-architecture`), then categorizes findings —
🔴 MUST FIX / 🟡 SHOULD FIX / 🟢 SUGGESTION. It **fixes every 🔴 blocking finding**, re-runs
the compile/lint check, and writes `docs/$TICKET_KEY/code-review-report.md`.

```bash
test -f docs/$TICKET_KEY/code-review-report.md || { echo "❌ code-review-report.md missing — code-review did not complete"; exit 1; }
```

Set the gate flag from the report:

| Flag | True when |
|---|---|
| `CODE_REVIEW_PASSED` | the report shows zero unfixed 🔴 blocking findings (🟡/🟢 may be deferred with a documented note) |

- **Any 🔴 blocking finding remains unfixed** → STOP. Do not proceed to tests. Fix it (or,
  if it needs a plan change, surface it to the user) and re-run `code-review` until
  `CODE_REVIEW_PASSED` is `true`.
- **All blocking findings fixed** → proceed to STEP 4. If `code-review` changed any files,
  re-capture `CHANGED_FILES` (STEP 3.2) so the test and audit steps see the fixes.

> **`parallel-checks` (3.5) vs `code-review` (3.6):** 3.5 is automated static analysis
> (lint / typecheck / format / secret-scan / design / architecture); 3.6 is the human-style
> review that reasons about the logic. Both run between implementation and tests — 3.5 first
> (clear the mechanical issues), then 3.6 (review the logic). `parallel-checks` even feeds
> its summary into `code-review`. Neither replaces the other.

---

## STEP 4 — Run All Test Tiers in Parallel  ·  delegates to `parallel-tests`  *(canonical Steps 6-8 of 12)*

Read `agent-sdlc/skills/parallel-tests/SKILL.md` completely and run it with `TICKET_KEY`,
`TASK_FILES` (= `CHANGED_FILES`), and `ACCEPTANCE_CRITERIA[]`.

It detects blockers, then dispatches three subagents concurrently — unit (Vitest +
pytest), API (Jest + supertest), E2E (Playwright). Each reads its own tier skill, runs its
suite with TC/AC traceability IDs, fixes what it can, and returns structured pass/fail
JSON. It writes `unit-test-report.md`, `api-test-report.md`, `e2e-report.md`, and
`parallel-test-summary.json`.

Set the gate flags from the aggregated summary:

| Flag | Source tier | True when |
|---|---|---|
| `UNIT_TESTS_PASSED` | unit | `failed === 0 && skipped === 0` |
| `API_TESTS_PASSED`  | api  | `failed === 0 && skipped === 0` |
| `PLAYWRIGHT_PASSED` | e2e  | `failed === 0 && skipped === 0` |

- **Any tier reports failures** → STOP. Report which tier failed; ask the user to fix the
  failing tier in isolation (re-dispatch only that subagent) or skip-and-proceed.
- **All pass (or intentionally skipped with documented blockers)** → record per-tier counts.

### 4.1 — Bridge: collect Playwright evidence into `docs/$TICKET_KEY/evidence/`  *(MANDATORY)*

`parallel-tests` writes Playwright screenshots under `playwright_tests/` — but the
`confluence` pre-flight gate (STEP 12) hard-requires PNGs in `docs/$TICKET_KEY/evidence/`.
Bridge them now or STEP 12 will block:

```bash
mkdir -p docs/$TICKET_KEY/evidence
find playwright_tests -type f -name '*.png' \( -path '*test-results*' -o -path '*screenshots*' \) -print0 2>/dev/null \
  | xargs -0 -I{} cp -f {} docs/$TICKET_KEY/evidence/ 2>/dev/null || true
ls docs/$TICKET_KEY/evidence/*.png >/dev/null 2>&1 \
  && echo "✅ evidence PNGs staged for Confluence" \
  || echo "⚠️ no Playwright PNGs found — confluence STEP 12 will block until evidence exists"
```

### 4.2 — UI fidelity vs. Figma (UI tickets with a linked Figma)  ·  delegates to `figma-ui-check`  *(canonical Step 8b)*

**If the ticket touches UI AND `REMOTE_LINKS[]` contains a `figma.com` URL**, read
`agent-sdlc/skills/figma-ui-check/SKILL.md` and run it (story-driven mode) to compare the
running UI against the design property-by-property. This satisfies CLAUDE.md UI Rule #4
(side-by-side verification). Resolve every unresolved delta before the PR, or document it
under "deviations from HTML/Figma" in the PR and Confluence page. Skip if no Figma is
linked (note the skip).

> **PR-gate flags:** `UNIT_TESTS_PASSED`, `API_TESTS_PASSED`, `PLAYWRIGHT_PASSED` are each
> `true` ONLY when the corresponding tier actually ran and every test passed. A skipped,
> not-run, or failed tier leaves its flag `false`. STEP 8 reads these before creating a PR.

> **Fallback to sequential:** if `parallel-tests` cannot dispatch, fall back to the
> sequential tier skills (`unit-tests`, `api-tests`, `e2e-tests`/`playwright-tests`, and
> `backend-tests` — see STEP 5). Report the fallback.

---

## STEP 5 — Backend Tests (pytest, sequential fallback ONLY)

> **Skip when STEP 4 ran successfully.** This exists only for the sequential fallback path
> when `parallel-tests` could not dispatch.

Read `agent-sdlc/skills/backend-tests/SKILL.md` completely and run it. It runs pytest for
all backend artifacts and saves `docs/$TICKET_KEY/backend-test-report.md`. If it reports
failures, STOP — do not proceed.

---

## STEP 7 — Verify Traceability  ·  delegates to `traceability`  *(canonical Step 9 of 12)*

Read `agent-sdlc/skills/traceability/SKILL.md` completely and run it.

It reads all test reports, builds the full requirement↔AC↔TC matrix, posts it to Jira, and
saves `docs/$TICKET_KEY/traceability-report.md`. Capture the markdown matrix as
`TRACEABILITY_TABLE` (required by STEP 12).

```bash
test -f docs/$TICKET_KEY/traceability-report.md || { echo "❌ traceability-report.md missing"; exit 1; }
```

**If the report shows `❌ CHECKS FAILED`** (any AC `❌ FAIL` / `⚠️ NOT RUN`) → STOP. Fix the
gap (missing code or test) and re-run traceability until all ACs are ✅. Do not proceed to
STEP 7.5. The PR is gated on this.

---

## STEP 7.5 — Run All Audits in Parallel  ·  delegates to `parallel-audits`  *(canonical Step 10 of 12)*

Read `agent-sdlc/skills/parallel-audits/SKILL.md` completely and run it with `TICKET_KEY`,
`CHANGED_FILES`, `ACCEPTANCE_CRITERIA[]`, and `HAS_PHI`.

It dispatches subagents concurrently — security (`security-check`: OWASP + secrets + IAM),
design (`desgin-audit`: DESIGN.md conformance + token hygiene), accessibility (WCAG 2.1
AA), HIPAA (`hipaa-check`, only when `HAS_PHI=true`), and advisory UI/UX passes. It
aggregates into `docs/$TICKET_KEY/parallel-audits-summary.json` and sets `AUDITS_PASSED`.

### 7.5.1 — Bridge: ensure `security-report.md` exists  *(MANDATORY)*

The `confluence` pre-flight gate (STEP 12) hard-requires `docs/$TICKET_KEY/security-report.md`.
**Direct the security subagent (the one reading `security-check`) to save its findings to
`docs/$TICKET_KEY/security-report.md`** in addition to the aggregate JSON. After the batch
returns, verify it and set `SECURITY_FINDINGS` from its contents:

```bash
test -f docs/$TICKET_KEY/security-report.md \
  || { echo "❌ security-report.md missing — confluence STEP 12 will block. Re-run the security tier and have it write that file."; exit 1; }
SECURITY_FINDINGS=$(cat docs/$TICKET_KEY/security-report.md)
```

| Flag | True when |
|---|---|
| `AUDITS_PASSED` | zero P0 across all audits AND (HIPAA skipped OR HIPAA passed) |

**If any audit returns a P0** → STOP. Surface it with file:line + remediation. Do not
auto-fix security/design/HIPAA P0s.

> **Fallback to sequential:** if `parallel-audits` cannot dispatch, fall back to
> `agent-sdlc/skills/security-check/SKILL.md` (which writes `security-report.md` directly),
> plus `hipaa-check` when `HAS_PHI=true`. Report the fallback.

---

## STEP 8 — Create Pull Request  *(canonical Step 11 of 12)*

Run the COMPULSORY COMPLETION GATES checklist (top of file) before proceeding.

### 8.0 — PR Creation Gate (MANDATORY — do not skip)

**⛔ A pull request MUST NOT be created unless static checks AND code review have passed,
the production build is green, the unit, API, and Playwright suites have all actually run
and fully passed, AND `AUDITS_PASSED` is true.**

**Build gate (MANDATORY for any frontend change).** Before creating the PR you MUST run the
production build and confirm it exits 0:

```bash
cd frontend && npm run build   # must exit 0 → sets BUILD_PASSED=true
```

This is non-negotiable for Next.js: `next build` runs route-type validation and other
compile-time checks that `tsc --noEmit` does not catch (e.g. an invalid Route export field).
A passing typecheck is NOT a substitute. If the build fails, the gate is unmet — fix it
before the PR. (`parallel-checks` runs this as `build-frontend` and folds it into
`CHECKS_PASSED`; this step is the explicit final confirmation at PR time.)

Check the gate flags (set in STEP 3.5, STEP 3.6, STEP 4, and STEP 7.5):

```text
CHECKS_PASSED   CODE_REVIEW_PASSED   BUILD_PASSED   UNIT_TESTS_PASSED   API_TESTS_PASSED   PLAYWRIGHT_PASSED   AUDITS_PASSED
```

- **All flags `true`** → proceed to 8.1.
- **Any is `false`, missing, or its suite did not run** → STOP. Do NOT create the PR, do
  NOT push silently. Report exactly which gate is unmet and ask:

---

> ## 🚧 PR Gate — Not All Gates Green
>
> | Gate | Status |
> |------|--------|
> | 🧹 Static checks | `${CHECKS_PASSED:-NOT RUN}` |
> | 🏗️ Production build (`npm run build`) | `${BUILD_PASSED:-NOT RUN}` |
> | 🔍 Code review (blocking fixed) | `${CODE_REVIEW_PASSED:-NOT RUN}` |
> | 🧪 Unit tests | `${UNIT_TESTS_PASSED:-NOT RUN}` |
> | 🔌 API tests | `${API_TESTS_PASSED:-NOT RUN}` |
> | 🎭 Playwright UI tests | `${PLAYWRIGHT_PASSED:-NOT RUN}` |
> | 🔒 Audits (P0-free) | `${AUDITS_PASSED:-NOT RUN}` |
>
> | Decision | Reply with |
> | -------- | ---------- |
> | 🔧 Fix first (recommended) | `FIX` |
> | ⚠️ Skip the gate and create the PR anyway | `SKIP AND CREATE PR` |
> | 🛑 Abort — don't create a PR | `ABORT` |

---

**⛔ WAIT for the user's reply.** Handle as:

- `FIX` → return to the failing step (STEP 3.6 for code review, STEP 4 for tests, STEP 7.5
  for audits), fix in isolation (re-dispatch only the failing subagent), re-run, re-check
  this gate.
- `SKIP AND CREATE PR` → user explicitly authorized the skip. Proceed to 8.1 and add a
  prominent warning to the PR body AND the Jira comment (8.6):
  > ⚠️ **Gate skipped by user authorization** — checks: `$CHECKS_PASSED`, code-review:
  > `$CODE_REVIEW_PASSED`, unit: `$UNIT_TESTS_PASSED`, api: `$API_TESTS_PASSED`,
  > playwright: `$PLAYWRIGHT_PASSED`, audits: `$AUDITS_PASSED`.
- `ABORT` → stop without creating a PR; leave the branch as-is; report status.

Never infer permission. Only the literal `SKIP AND CREATE PR` authorizes a bypass.

### 8.1 — Stage and commit

Never commit: `.env`, `*.key`, `*.pem`, `*.p12`, `node_modules/`, `.next/`, `__pycache__/`.

> A human may run the user-invocable `/commit` skill instead; this executor commits inline
> (the `commit` skill is `disable-model-invocation: true` and is never auto-invoked here).

```bash
git add frontend/src/<files_changed> playwright_tests/<specs> api_tests/<specs> backend/<files> docs/$TICKET_KEY supabase/migrations/<new> 2>/dev/null
git diff --staged --stat

git commit -m "feat($TICKET_KEY): $STORY_TITLE

Jira: $TICKET_KEY ($TICKET_URL)

Story: $STORY_ID
Requirements: <FR/NFR IDs>
Acceptance Criteria: <AC IDs>

Changes:
- <file>: <what changed and why>
- <test_file>: <what is tested>

Co-Authored-By: Jira Story Executor <sdlc-bot>"
```

### 8.2 — Push branch

```bash
git push -u origin "$BRANCH"
```

### 8.3 — Determine target branch

```bash
DEFAULT_BRANCH=$(git remote show origin | grep 'HEAD branch' | awk '{print $NF}')
```

### 8.4 — Build PR body

```bash
TRACEABILITY=$(cat docs/$TICKET_KEY/traceability-report.md 2>/dev/null || echo "Not available.")

REPO_OWNER=$(git remote get-url origin | sed -E 's|.*github.com[:/]([^/]+)/.*|\1|')
REPO_NAME=$(git remote get-url origin | sed -E 's|.*github.com[:/][^/]+/([^.]+)(\.git)?$|\1|')
SS_BASE="https://github.com/$REPO_OWNER/$REPO_NAME/raw/$BRANCH/docs/$TICKET_KEY/evidence"
SS_SECTION=""
while IFS= read -r F; do
  [ -z "$F" ] && continue
  B=$(basename "$F")
  SS_SECTION="${SS_SECTION}**${B}**"$'\n'"![${B}](${SS_BASE}/${B})"$'\n\n'
done < <(find docs/$TICKET_KEY/evidence -name "*.png" 2>/dev/null | sort)

cat > /tmp/pr-body.txt <<PRBODY
## [$TICKET_KEY] $STORY_TITLE

**Jira:** $TICKET_URL
**Persona:** $STORY_PERSONA
**Priority:** $STORY_PRIORITY

## Test Results

| Suite | Passed | Total |
|-------|--------|-------|
| Unit  | $PASSED | $TOTAL |
| API   | $API_PASSED | $API_TOTAL |
| E2E   | $E2E_PASSED | $E2E_CHECKS |

## Traceability

$TRACEABILITY

## E2E Screenshots

${SS_SECTION:-*No screenshots found.*}
PRBODY
```

### 8.5 — Create the pull request

```bash
PR_URL=$(gh pr create --base "$DEFAULT_BRANCH" \
  --title "[$TICKET_KEY] $STORY_TITLE" --body-file /tmp/pr-body.txt)
echo "PR created: $PR_URL"
```

If `gh` is unavailable, fall back to the GitHub REST API (`POST /repos/{owner}/{repo}/pulls`
with `$GITHUB_TOKEN`), using `head=$BRANCH`, `base=$DEFAULT_BRANCH`.

### 8.6 — Link PR back to Jira (clickable)

```yaml
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
  body:               # ADF — PR URL wrapped in a link mark, NOT a markdown string
    type: doc
    version: 1
    content:
      - type: heading
        attrs: { level: 3 }
        content: [{ type: text, text: "🚀 Pull Request Created" }]
      - type: paragraph
        content:
          - type: text
            text: "[$TICKET_KEY] $STORY_TITLE"
            marks: [{ type: link, attrs: { href: "$PR_URL" } }]
```

Also register the PR as a remote link (Development panel) via
`mcp__claude_ai_Atlassian__fetch` `POST $JIRA_SPACE_URL/rest/api/3/issue/$TICKET_KEY/remotelink`
(`globalId: github-pr-$TICKET_KEY`). *(The `confluence` skill at STEP 12 re-verifies both
remote links in its CHECK 4 — this is the first registration.)*

### 8.7 — Transition Jira ticket to In Review

```yaml
Tool: mcp__claude_ai_Atlassian__getTransitionsForJiraIssue   # → find "In Review" id
Tool: mcp__claude_ai_Atlassian__transitionJiraIssue
Args: { cloudId: <CLOUD_ID>, issueIdOrKey: <TICKET_KEY>, transitionId: <id_for_in_review> }
```

### 8.8 — Confirm

Print `PR_URL`. Store it as `PR_URL` for STEP 12.

---

## STEP 8.5 — Publish All Documentation in Parallel  ·  delegates to `parallel-docs` → `confluence`  *(canonical Step 12 of 12)*

Run the COMPULSORY COMPLETION GATES checklist before reporting done.

**Pre-flight — the three artifacts `confluence` hard-requires must already exist:**

```bash
test -f docs/$TICKET_KEY/security-report.md      || { echo "❌ missing security-report.md (STEP 7.5.1)"; exit 1; }
test -f docs/$TICKET_KEY/traceability-report.md  || { echo "❌ missing traceability-report.md (STEP 7)"; exit 1; }
ls docs/$TICKET_KEY/evidence/*.png >/dev/null 2>&1 || { echo "❌ missing evidence PNGs (STEP 4.1)"; exit 1; }
```

Read `agent-sdlc/skills/parallel-docs/SKILL.md` completely and run it. It verifies all
upstream artifacts (`Plan.md`, `tasks.md`, `parallel-test-summary.json`,
`parallel-checks-summary.json`, `parallel-audits-summary.json`, `traceability-report.md`)
+ `PR_URL`, then dispatches three subagents — Confluence page body (via the `confluence`
skill), Jira comment ADF, README diff. The main thread then:

1. Verifies all three drafts (clickable links, per-AC evidence table, README diff applies).
2. Posts the Confluence page first → captures `CONFLUENCE_PAGE_URL`.
3. Injects that URL into the Jira comment ADF and posts it.
4. Applies the README diff if needed.
5. Aggregates into `docs/$TICKET_KEY/parallel-docs-summary.json` and sets `DOCS_PUBLISHED`.

**Before invoking, ensure these session variables are set** (the `confluence` skill
requires them and its CHECK 1–4 are hard gates):

- `THOUGHT_PROCESS` — built from this session's reasoning (Section 3 format)
- `USER_DECISIONS` — from `brainstorm` clarifying Q&A (Section 3B format)
- `DEVELOPMENT_JOURNAL` — chronological session log (Section 3C format)
- `SECURITY_FINDINGS` — from `docs/$TICKET_KEY/security-report.md` (STEP 7.5.1)
- `TRACEABILITY_TABLE` — from `docs/$TICKET_KEY/traceability-report.md` (STEP 7)
- `PLAYWRIGHT_SCREENSHOTS` — Playwright E2E evidence: the PNG filenames in
  `docs/$TICKET_KEY/evidence/` (staged by the STEP 4.1 bridge). **Required** — the
  `confluence` pre-flight gate (Section 1.3) and CHECK 2 (mediaSingle nodes embedded)
  block the publish if no screenshots exist.
- `CONFLUENCE_SPACE_KEY`, `JIRA_SPACE_URL` — from `.env`
- `PR_URL`, `BRANCH`, test counts, `TICKET_KEY`, `STORY_*` — already set

Populate `PLAYWRIGHT_SCREENSHOTS` from the evidence directory the STEP 4.1 bridge filled
(this is the same directory the STEP 8.5 pre-flight just verified):

```bash
PLAYWRIGHT_SCREENSHOTS=$(ls docs/$TICKET_KEY/evidence/*.png 2>/dev/null | xargs -n1 basename)
[ -n "$PLAYWRIGHT_SCREENSHOTS" ] || { echo "❌ no Playwright evidence in docs/$TICKET_KEY/evidence/ — re-run the STEP 4.1 bridge before publishing"; exit 1; }
echo "$PLAYWRIGHT_SCREENSHOTS" | wc -l | xargs echo "Playwright evidence PNGs:"
```

The `confluence` skill uploads each PNG via `scripts/upload-screenshots.sh` and embeds it
as an ADF `mediaSingle` node (its SECTION 6B) — never as a markdown image or GitHub URL.

| Flag | True when |
|---|---|
| `DOCS_PUBLISHED` | Confluence page reachable (HTTP 200) AND Jira comment posted with clickable PR + Confluence `link` marks AND (README skipped OR diff applied) — i.e. `confluence` CHECK 1–4 all pass |

After it returns, `CONFLUENCE_PAGE_URL` is available for the final summary.

> **Fallback to sequential:** if `parallel-docs` cannot dispatch, fall back to invoking
> `agent-sdlc/skills/confluence/SKILL.md` directly (it runs the same pre-flight gate and
> CHECK 1–4). Report the fallback.

---

## STEP 9 — Post Usage Summary

```yaml
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  comment: |
    ### 📊 Claude Usage — Story Execution Summary

    | Metric | Value |
    |--------|-------|
    | 🤖 Model | $MODEL_ID |
    | 📋 Story | $STORY_ID |
    | 🎫 Jira Ticket | $TICKET_KEY |
    | 🧪 Unit tests | $PASSED / $TOTAL passed |
    | 🔌 API tests | $API_PASSED / $API_TOTAL passed |
    | 🎭 E2E tests | $E2E_PASSED / $E2E_CHECKS passed |
    | 🔒 Audits | P0-free ✅ |
    | 🔗 Traceability | verified ✅ |
    | 🚀 PR | $PR_URL |
    | 📄 Confluence | $CONFLUENCE_PAGE_URL |
```

---

## STEP 10 — Final Run Summary Report

After all tickets in `TARGET_TICKETS` are processed, print:

```text
════════════════════════════════════════════════════════
  Jira Story Executor — Run Complete
════════════════════════════════════════════════════════

Tickets Processed:
  ✅ ICSCP-5  — View prior authorization queue     PR #42
  ✅ ICSCP-6  — Filter the queue                   PR #43
  ❌ ICSCP-8  — Open request details               FAILED (see below)

Skill pipeline (per ticket): jira-context → brainstorm → create-tasks →
  implement-code → parallel-checks → code-review → parallel-tests → traceability →
  parallel-audits → PR → parallel-docs/confluence

Failures:
  ICSCP-8: tasks.md never generated — create-tasks did not run. Re-run.

Test Summary:
  Unit: 66 passed   API: 12 passed   Playwright: 8 passed

Next Steps:
  1. Fix ICSCP-8 and re-run: /jira-story-executor ICSCP-8
  2. Review and merge open PRs in dependency order

════════════════════════════════════════════════════════
```

---

## FAILURE HANDLER

If any step fails unexpectedly:

```yaml
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  comment: "⚠️ **Workflow Failed**\n\nFailed step: [step name + which skill].\n\nThe claude-plan-ready label has been removed. Once investigated, reply APPROVED to retry."

Tool: mcp__claude_ai_Atlassian__editJiraIssue
Args:
  update:
    labels: [{"remove": "claude-plan-ready"}, {"remove": "claude-assigned"}]
```

Always name **which skill** owned the failed step (e.g. "STEP 3 — implement-code") so the
fix targets the right delegate.

---

## ERROR HANDLING

### Atlassian MCP not connected / auth expired (401)
→ `jira-context` and `confluence` both detect this and stop with setup instructions
  (Settings → MCP servers → `https://mcp.atlassian.com/v1/mcp`; re-authenticate). Honor
  their stop — do not retry raw MCP calls yourself.

### A required skill output is missing on disk
→ The step is INCOMPLETE. Re-invoke that skill; do not improvise the artifact by hand.
  Common cases: `tasks.md` (STEP 3 — re-run `create-tasks`), `security-report.md`
  (STEP 7.5.1 — re-run the security tier and have it write the file), evidence PNGs
  (STEP 4.1 — re-run the bridge after the E2E tier).

### `create-tasks` skipped / `tasks.md` absent
→ `implement-code` hard-stops without it. Return to Plan Step 4 and run `create-tasks`
  before any implementation.

### Branch name is `feat/$TICKET_KEY` (legacy) instead of `feature/$TICKET_KEY-<slug>`
→ Rename: `git branch -m feat/$TICKET_KEY $BRANCH`. The convention is
  `feature/$TICKET_KEY-<slug>` (CLAUDE.md rule #2 + repo history).

### Ticket has no linked story ID / missing required fields
→ `jira-context` posts a "missing ticket information" comment and stops. Add the missing
  fields and re-run. Never generate code for a ticket with no traceability to a user story.

### Confluence pre-flight blocks (security/traceability/screenshots)
→ One of the three required artifacts is missing. Produce it (STEP 7.5.1 / STEP 7 /
  STEP 4.1) and re-run STEP 8.5. Never write "N/A" for these sections.

### Playwright failures — app not running
→ `cd frontend && npm run dev &`, wait ~10s, retry the E2E tier.

### Pytest failures — module not found
→ `cd backend && PYTHONPATH=. python -m pytest tests/`.

### GitHub CLI unavailable for PR creation
→ Fall back to the GitHub REST API in STEP 8.5 (`GITHUB_TOKEN` required).

### Supabase migration needed but not applied to both targets
→ Re-run `supabase-migrations` (STEP 3.1): local `db reset` first, then remote `db push`
  (gated on explicit user `APPLY`). Drift between local and remote is a defect.
