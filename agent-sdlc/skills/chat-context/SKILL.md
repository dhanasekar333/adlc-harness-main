---
name: chat-context
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Build the SDLC context object from a feature description given directly in chat, with no Jira ticket. The chat-mode counterpart to jira-context — extracts title, acceptance criteria, persona, test cases, and target files from the description (asking the user for anything required but missing), derives a slug used as TICKET_KEY, and detects the project's tooling capability map. Triggers on \"/chat-context\", \"build this feature: ...\", \"run the SDLC on this description\", or when invoked by story-executor with no ticket key."
---

# Chat Context

Turn a free-form feature description from the conversation into the **same structured
context object** that `jira-context` returns, so every downstream `agent-sdlc` skill
(`brainstorm`, `create-tasks`, `implement-code`, `parallel-checks`, `code-review`,
`parallel-tests`, `traceability`, `parallel-audits`) runs unchanged — with no Jira ticket,
no Atlassian MCP, no tokens, and no auth.

This is the chat-first counterpart to `jira-context`. `jira-context` sources the order
from a ticketing system; `chat-context` takes the order at the counter. The kitchen (the
rest of the pipeline) works the same either way.

**Usage:**
```
/chat-context <feature description>   → build the context object from the given text
/chat-context                          → build it from the preceding conversation
```

Arguments: `$ARGUMENTS`

---

## ⛔ COMPULSORY — Local mode contract (cannot be skipped)

1. **No Jira, no MCP, no network.** This skill performs zero Atlassian/Jira calls, zero
   transitions, labels, or comments. It is pure local extraction plus a couple of quick
   filesystem probes.
2. **Never fabricate acceptance criteria.** A title and at least one acceptance criterion
   are required. If either is missing from the description, ASK the user and stop until
   provided. Inventing ACs to keep moving is a failure.
3. **`TICKET_KEY = SLUG`.** Set `TICKET_KEY` to the confirmed slug so that every
   downstream skill's `docs/$TICKET_KEY/` and `feature/$TICKET_KEY` paths resolve to
   `docs/$SLUG/` and `feature/$SLUG` with no other changes anywhere.
4. **Emit `MODE=local`.** Include `"MODE": "local"` in the context object. The
   Jira-coupled skills (`create-tasks`, `traceability`, `confluence`) read this and skip
   their Jira/Confluence-link substeps while still writing every on-disk artifact.

---

## STEP 1 — Gather the description

Read the feature description from `$ARGUMENTS`. If `$ARGUMENTS` is empty, use the most
recent substantive description from the preceding conversation. If neither exists, ask:

> **What are we building?** Describe the feature — a title and what "done" looks like
> (one or more acceptance criteria). Optionally: who it's for (persona), key test cases,
> and which files/areas it touches.

Do not proceed until you have text to work with.

---

## STEP 2 — Extract fields

Parse the description into the context-object fields. Extract what is present; leave the
rest for STEP 3 to fill or infer.

| Field | How to derive | Variable |
|-------|---------------|----------|
| Title | The one-line name of the feature (first heading, first sentence, or ask) | `STORY_TITLE` |
| Story ID | A local identifier — reuse the slug (below) unless the user gave one | `STORY_ID` |
| Persona | "As a … / For …" phrasing, else infer a reasonable end-user, else `null` | `STORY_PERSONA` |
| Priority | Only if stated, else `Medium` | `STORY_PRIORITY` |
| Issue type | Infer `Feature` / `Bug` / `Chore` from the wording | `ISSUE_TYPE` |
| Acceptance criteria | Explicit "done when …", bullet lists, or Given/When/Then; assign local IDs `AC-001`, `AC-002`, … | `ACCEPTANCE_CRITERIA[]` |
| Test cases | Explicit test scenarios if given; assign `TC-001`, …; else leave empty (tests skill derives from ACs) | `TEST_CASES[]` |
| Requirements | Explicit FR/NFR/BR statements if given | `LINKED_REQUIREMENTS[]` |
| Code artifacts | File paths or component/area names the user named | `CODE_ARTIFACTS[]` |

Acceptance-criteria and test-case IDs are internal machine IDs (used in traceability and
test names, e.g. `[TC-001][AC-001]`). They live only in local artifacts — there is no
Jira here, so the cross-project bare-token concern does not apply.

---

## STEP 3 — Fill required gaps interactively

A **title** and **at least one acceptance criterion** are required.

- If the title is missing or vague, propose one from the description and ask the user to
  confirm or replace it.
- If there are zero acceptance criteria, ask the user to provide them:

  > I need at least one acceptance criterion — a concrete, checkable statement of what
  > "done" means (e.g. "Given a signed-in user, when they open /faq, then the page lists
  > all published FAQs"). What are the acceptance criteria?

Persona, test cases, requirements, and code artifacts are **optional** — infer them when
reasonable, otherwise leave them empty/`null`. Do not block on optional fields.

---

## STEP 4 — Derive and confirm the slug

Derive a slug from the confirmed title, then confirm it with the user:

```bash
SLUG=$(echo "$STORY_TITLE" | tr '[:upper:]' '[:lower:]' \
        | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -d- -f1-5)
echo "Proposed slug: $SLUG   →   docs/$SLUG/   branch feature/$SLUG"
```

Show the proposed slug and let the user confirm or edit it. On confirmation set
`TICKET_KEY="$SLUG"`.

**Collision check:** if `docs/$SLUG/` already exists, warn and offer to (a) reuse it,
(b) append a numeric suffix (`$SLUG-2`), or (c) pick a new slug. Do not silently overwrite
another run's artifacts.

---

## STEP 5 — Detect the project capability map

Chat mode runs on arbitrary projects, so downstream gates must not assume tooling exists.
Probe the repo for the tooling each phase needs and record what is actually present.
These are read-only filesystem checks — no installs, no execution.

```bash
cap() { echo "  $1 = $2"; }
echo "Capability map:"
# Node / frontend tooling
test -f package.json                                   && HAS_PKG=1        || HAS_PKG=0
grep -q '"build"'    package.json 2>/dev/null          && HAS_BUILD=1      || HAS_BUILD=0
test -f tsconfig.json                                  && HAS_TSC=1        || HAS_TSC=0
ls .eslintrc* eslint.config.* 2>/dev/null | grep -q .  && HAS_ESLINT=1     || HAS_ESLINT=0
grep -Eq 'vitest|jest' package.json 2>/dev/null        && HAS_JS_UNIT=1    || HAS_JS_UNIT=0
ls **/playwright.config.* playwright.config.* 2>/dev/null | grep -q . && HAS_PW=1 || HAS_PW=0
test -d api_tests                                      && HAS_API=1        || HAS_API=0
# Python / backend tooling
{ test -f pyproject.toml || test -f setup.cfg; }       && HAS_PYPROJECT=1  || HAS_PYPROJECT=0
grep -Eq 'ruff'  pyproject.toml 2>/dev/null            && HAS_RUFF=1       || HAS_RUFF=0
grep -Eq 'mypy'  pyproject.toml 2>/dev/null            && HAS_MYPY=1       || HAS_MYPY=0
{ grep -Eq 'pytest' pyproject.toml 2>/dev/null || test -d tests; } && HAS_PYTEST=1 || HAS_PYTEST=0
cap eslint "$HAS_ESLINT"; cap tsc "$HAS_TSC"; cap ruff "$HAS_RUFF"; cap mypy "$HAS_MYPY"
cap build "$HAS_BUILD"; cap js_unit "$HAS_JS_UNIT"; cap api_tests "$HAS_API"
cap playwright "$HAS_PW"; cap pytest "$HAS_PYTEST"
```

Record the results in the context object under `CAPABILITIES`. Each downstream gate
consults this map: a gate whose tooling is absent resolves to
`SKIPPED (not applicable)` — it is neither a hard block nor a silent pass, and the skip is
logged. `code-review` needs no tooling and always runs.

---

## STEP 6 — Create the docs directory

```bash
mkdir -p docs/$TICKET_KEY
echo "# $TICKET_KEY — $STORY_TITLE" > docs/$TICKET_KEY/README.md
```

---

## STEP 7 — Build and return the context object

Return a structured context object with the identical shape `jira-context` produces, plus
the two local-mode additions (`MODE`, `CAPABILITIES`):

```json
{
  "MODE": "local",
  "TICKET_KEY": "faq-page",
  "TICKET_URL": null,
  "CLOUD_ID": null,
  "STORY_ID": "faq-page",
  "STORY_TITLE": "FAQ page",
  "STORY_PERSONA": "As a signed-in user...",
  "STORY_PRIORITY": "Medium",
  "ISSUE_TYPE": "Feature",
  "TICKET_STATUS": "local",
  "LABELS": [],
  "ASSIGNEE_ACCOUNT_ID": null,
  "LINKED_REQUIREMENTS": [],
  "ACCEPTANCE_CRITERIA": [
    { "id": "AC-001", "text": "Given ... When ... Then ..." }
  ],
  "TEST_CASES": [],
  "CODE_ARTIFACTS": [],
  "REMOTE_LINKS": [],
  "API_SPECS": [],
  "CURRENT_USER_ACCOUNT_ID": null,
  "CAPABILITIES": {
    "eslint": false, "tsc": true, "ruff": false, "mypy": false,
    "build": true, "js_unit": true, "api_tests": false,
    "playwright": true, "pytest": false
  }
}
```

Jira-only fields (`TICKET_URL`, `CLOUD_ID`, `ASSIGNEE_ACCOUNT_ID`,
`CURRENT_USER_ACCOUNT_ID`) are `null` in local mode. Downstream skills that consume them
guard on `MODE=local` and skip the corresponding Jira work.

---

## STEP 8 — Print summary

```
════════════════════════════════════════════════════
  Chat Context — Result  (MODE=local, no Jira)
════════════════════════════════════════════════════

  Slug   : faq-page   →   docs/faq-page/   branch feature/faq-page
  Title  : FAQ page
  Persona: As a signed-in user...
  Type   : Feature  |  Priority: Medium

  Acceptance Criteria : 2 (AC-001, AC-002)
  Test Cases          : 0 (derived from ACs at test time)
  Code Artifacts      : 0
  Capabilities        : tsc build js_unit playwright  (eslint/ruff/mypy/api/pytest absent)

  ✅ Context object ready — pass to /story-executor or other skills.
════════════════════════════════════════════════════
```

---

## ERROR HANDLING

### No description provided
→ Ask the user for the feature description (STEP 1). Never invent one.

### No acceptance criteria and the user won't give any
→ Stop. The pipeline cannot verify "done" without at least one AC. Explain that
  traceability and tests need a checkable criterion, and ask again.

### Slug collides with an existing docs directory
→ Warn and offer reuse / suffix / new-slug (STEP 4). Never overwrite silently.

### Description names a Jira ticket key
→ The user probably wants the Jira flow. Suggest `/jira-story-executor <KEY>` instead,
  which fetches the ticket via the Atlassian MCP. Only continue in local mode if the user
  confirms they want to work from the chat description without touching Jira.

---

## Next Step

Chat context loaded (`MODE=local`). Suggest to the user:

> **Step 2 of 12 →** Run `/brainstorm` (seeded with this context) to clarify requirements,
> explore the solution space, and produce `docs/$TICKET_KEY/Plan.md`. Or run
> `/story-executor` to drive the full chat-first pipeline end to end.
