---
name: confluence
description: Publish a structured story-execution summary to Confluence and comment the page URL back on the originating Jira ticket. Embeds real rendered artifact content (Plan, tasks, test results, traceability, evidence images) as ADF — never file paths. Invoked at the end of an SDLC workflow or standalone. Triggers on "publish to Confluence", "write the evidence page", "document this ticket in Confluence".
---

# Confluence Documentation Publisher

Publish a structured story execution summary to Confluence and comment the page URL
back on the originating Jira ticket. Designed to be called at the end of any SDLC
workflow (jira-story-executor, etc.) or standalone.

## ⛔ Mode — Jira-linked vs. standalone (chat) mode

This skill runs in two modes; detect which from the caller:

- **Jira mode (default).** A Jira ticket exists (`TICKET_KEY` is a real Jira key,
  `CLOUD_ID` set, `MODE` unset or ≠ `local`). Publish the page **and** post the clickable
  Jira comment linking the page + PR. All rules below apply in full.
- **Standalone / local mode (`MODE=local`, no Jira ticket).** Invoked by `story-executor`
  or directly when there is no ticket, and only when the user has explicitly asked for a
  Confluence page. Publish the standalone page with the same real, embedded content, but:
  **skip the Jira comment and the Jira backlink entirely** — there is no ticket to comment
  on. In this mode the "Link completeness & clickability" gate below applies only to the
  PR link inside the page body (when `$PR_URL` is set); the Jira-comment CHECK 3/CHECK 4
  requirements do not apply. `CONFLUENCE_SPACE_KEY` is still required (rule 3). The
  "Embed real content" gate applies in full — a standalone page must still embed real
  artifact content, never file paths.

Everything from here down describes Jira mode; apply the local-mode carve-outs above when
`MODE=local`.

## ⛔ COMPULSORY — Link completeness & clickability (blocking, cannot be skipped)

1. **The Jira comment MUST contain clickable links to BOTH** (a) the Confluence evidence page and (b) the PR (when `$PR_URL` is set). A comment that names the page without linking it is a FAILURE.
2. **All URLs are clickable links, never plain text.** In Jira/Confluence use ADF `text` nodes with `link` marks; bare URL strings do not hyperlink.
3. **The Confluence space comes from `.env` (`CONFLUENCE_SPACE_KEY`).** Never guess or hardcode a space. If unset, stop and ask.
4. **CHECK 3 is a hard gate.** It MUST verify BOTH the Confluence page URL and (if set) the PR URL are present as ADF `link` marks in the latest comment. If either is missing or plain text, re-post the comment and re-run the check before declaring success.

## ⛔ COMPULSORY — Embed real content, NEVER local file paths (blocking, cannot be skipped)

**The page MUST contain the actual rendered content of every artifact — never a pointer to a file on disk.** A Confluence reader has no access to the repo; a path like `docs/ICSCP-67/Plan.md` is dead, useless text.

**FORBIDDEN — these will FAIL CHECK 5 and block publish:**

```
❌ Plan: docs/ICSCP-67/Plan.md
❌ Tasks: docs/ICSCP-67/tasks.md
❌ Test audit JSON: docs/ICSCP-67/parallel-test-summary.json
❌ See docs/ICSCP-67/traceability-report.md for details
❌ Security report: docs/ICSCP-67/security-report.md
```

**REQUIRED — read the file, then embed its rendered content as proper ADF:**

| Instead of writing this path… | …READ the file and embed |
|-------------------------------|--------------------------|
| `docs/$KEY/Plan.md` | The full plan text, as headings + paragraphs + the **Implementation Plan** section |
| `docs/$KEY/tasks.md` | The task breakdown, rendered as a list or table |
| `docs/$KEY/parallel-test-summary.json` | The parsed counts, rendered as the **Test Results** table |
| `docs/$KEY/traceability-report.md` | The matrix, rendered as the **Traceability Matrix** table |
| `docs/$KEY/security-report.md` | The findings, rendered as the **Security Notes** bullet list |
| `docs/$KEY/parallel-audits-summary.json` | The audit verdicts, rendered into Security Notes / Execution Summary |
| `docs/$KEY/evidence/*.png` | The image itself, embedded via `mediaSingle` (SECTION 6B) |

**Rule:** Before building each section of the page body, `cat`/read the corresponding artifact file and transcribe its substance into the ADF body. The ONLY acceptable URLs on the page are the clickable Jira ticket link, the GitHub PR link, and the Confluence/Mermaid macro assets. No `docs/...`, no `frontend/...`, no `backend/...` path appears as a content reference (file paths inside the **Files Changed** table and in `file:line` evidence cells are allowed — those describe what changed, they are not "go read this file" pointers).

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "publish the docs/evidence for PCAT-8 to Confluence" | run this skill scoped to that ticket |
| "document this story on Confluence" | build the page and comment its URL on the ticket |
| "push the execution summary to Confluence" | run standalone with the current context |

---

> ## ⛔ RENDERING RULES — READ BEFORE BUILDING THE PAGE BODY
>
> **Rule 1 — Mermaid diagrams:** NEVER use markdown fenced code blocks (` ```mermaid ``` `).
> They render as raw code in Confluence. You MUST use the ADF extension node described
> in **SECTION 6A**. This is non-negotiable — every diagram must use that node format.
>
> **Rule 2 — PNG/screenshot images:** NEVER use markdown `![]()` syntax. It does not
> render in Confluence ADF. Use the `mediaSingle` + `media` ADF node described in
> **SECTION 6B** instead.
>
> **Rule 3 — All content is ADF:** The full page body is an ADF JSON document. Every
> section, heading, table, image, and diagram must be a valid ADF node. No raw markdown
> strings may appear at the top level of the ADF `content` array.

---

**Usage:**

```text
/confluence                          → Publish summary for current story in session
/confluence PROJ-8                   → Publish summary for a specific Jira ticket key
/confluence --story US-003           → Publish summary for a GitHub-tracked story
```

Arguments: `$ARGUMENTS`

---

## CALLER CONTRACT — Variables Expected from the Calling Workflow

When invoked from another command file (e.g. `jira-story-executor.md`),
the following variables must already be set in the session. If this skill is invoked
standalone, it will attempt to reconstruct them from Jira or GitHub.

| Variable | Source | Description |
|----------|--------|-------------|
| `TICKET_KEY` | Jira | Jira issue key, e.g. `PROJ-8` |
| `TICKET_URL` | Jira | Full browse URL for the Jira ticket |
| `STORY_ID` | Story CSV / Jira | User story ID, e.g. `US-003` |
| `STORY_TITLE` | Jira / GitHub | One-line feature title |
| `STORY_PERSONA` | Jira / GitHub | "As a <role> I want…" statement |
| `STORY_PRIORITY` | Jira / GitHub | High / Medium / Low |
| `LINKED_REQUIREMENTS` | Jira / CSV | Comma-separated FR/NFR/BR IDs |
| `ACCEPTANCE_CRITERIA` | Jira / CSV | AC entries verified during execution |
| `IMPLEMENTATION_PLAN` | Session | The plan text posted at Phase 1 |
| `FILES_CHANGED` | Session | List of files created / modified |
| `PASSED` | Session | Unit test passed count |
| `TOTAL` | Session | Unit test total count |
| `E2E_PASSED` | Session | E2E test passed count |
| `E2E_CHECKS` | Session | E2E test total count |
| `PR_URL` | GitHub | Pull request URL |
| `BRANCH` | Git | Feature branch name |
| `TRACEABILITY_TABLE` | Session | Markdown table from traceability-check |
| `THOUGHT_PROCESS` | Session | Claude's reasoning log (see Section 2) |
| `SECURITY_FINDINGS` | Session | Output from `/security-check` — blocking findings fixed + recommendations |
| `USER_DECISIONS` | Session | Structured Q&A from brainstorm clarifying questions (see Section 3B) |
| `DEVELOPMENT_JOURNAL` | Session | Chronological log of every significant event, blocker, user correction, and decision during implementation (see Section 3C) |
| `PLAYWRIGHT_SCREENSHOTS` | `docs/$TICKET_KEY/evidence/` | Array of screenshot filenames from Playwright E2E runs — **required** |

**`SECURITY_FINDINGS`, `TRACEABILITY_TABLE`, and `PLAYWRIGHT_SCREENSHOTS` are REQUIRED** — the
pre-flight gate in Section 1.3 blocks publish if any of these are missing.
All other variables not set are left as `N/A` in the page.

---

## SECTION 1 — Configuration

### 1.1 — Load Confluence config from .env

```bash
if [ -f .env ]; then
  export $(grep -E '^(CONFLUENCE|JIRA)_(SPACE_KEY|SPACE_URL|PROJECT_KEY)=' .env | xargs)
fi

echo "CONFLUENCE_SPACE_KEY = ${CONFLUENCE_SPACE_KEY:-❌ NOT SET}"
echo "JIRA_SPACE_URL       = ${JIRA_SPACE_URL:-❌ NOT SET}"
echo "JIRA_PROJECT_KEY     = ${JIRA_PROJECT_KEY:-❌ NOT SET}"
```

Required `.env` entries:

```bash
JIRA_PROJECT_KEY=CAT                            # Jira project prefix
JIRA_SPACE_URL=https://your-org.atlassian.net   # Atlassian base URL
CONFLUENCE_SPACE_KEY=ENG                        # Confluence space where pages are created
CONFLUENCE_TOKEN=<atlassian-api-token>          # Atlassian API token (for screenshot uploads)
CONFLUENCE_USER_EMAIL=<atlassian-account-email> # Email tied to the API token (Basic auth)
```

If `JIRA_SPACE_URL` or `CONFLUENCE_SPACE_KEY` are missing, stop and tell the user:
> **Action required:** Add the missing variables to your `.env` file.

### 1.2 — Verify Atlassian MCP is available

```yaml
Tool: mcp__claude_ai_Atlassian__atlassianUserInfo
```

If this fails, stop and tell the user:
> **Action required:** Connect the Atlassian MCP server in Claude Code settings
> at `https://mcp.atlassian.com/v1/mcp`, then re-run.

Store the returned `accountId` as `MY_ACCOUNT_ID`.

```yaml
Tool: mcp__claude_ai_Atlassian__getAccessibleAtlassianResources
```

Store the matching `cloudId` for this org as `CLOUD_ID`.

---

## SECTION 1.3 — Mandatory Pre-flight Gate ⛔

**Run this BEFORE building the page body. Do NOT publish a partial page.**

All three evidence artifacts are REQUIRED. Missing any one is a hard block.

```bash
# 1. Security report — load from file if not in session
if [ -z "$SECURITY_FINDINGS" ] && [ -f "docs/$TICKET_KEY/security-report.md" ]; then
  SECURITY_FINDINGS=$(cat "docs/$TICKET_KEY/security-report.md")
fi
if [ -z "$SECURITY_FINDINGS" ]; then
  echo "❌ BLOCKED: Security report missing. Run /security-check $TICKET_KEY first, then re-run /confluence."
  exit 1
fi

# 2. Traceability report — load from file if not in session
if [ -z "$TRACEABILITY_TABLE" ] && [ -f "docs/$TICKET_KEY/traceability-report.md" ]; then
  TRACEABILITY_TABLE=$(cat "docs/$TICKET_KEY/traceability-report.md")
fi
if [ -z "$TRACEABILITY_TABLE" ]; then
  echo "❌ BLOCKED: Traceability report missing. Run /traceability $TICKET_KEY first, then re-run /confluence."
  exit 1
fi

# 3. Playwright evidence screenshots
EVIDENCE_DIR="docs/$TICKET_KEY/evidence"
PNG_COUNT=$(ls "$EVIDENCE_DIR"/*.png 2>/dev/null | wc -l)
if [ -z "$PLAYWRIGHT_SCREENSHOTS" ] && [ "$PNG_COUNT" -eq 0 ]; then
  echo "❌ BLOCKED: No Playwright evidence screenshots in $EVIDENCE_DIR/. Run /playwright-tests $TICKET_KEY first, then re-run /confluence."
  exit 1
fi
```

| Artifact | Block message |
|----------|---------------|
| Security report | ❌ Run `/security-check $TICKET_KEY` — report required before Confluence publish |
| Traceability report | ❌ Run `/traceability $TICKET_KEY` — report required before Confluence publish |
| Playwright screenshots | ❌ No PNGs in `docs/$TICKET_KEY/evidence/` — run `/playwright-tests $TICKET_KEY` first |

**Never silently skip or write "N/A" for these three sections.** If any block fires: stop, show the message, and wait for the user to fix the gap.

---

## SECTION 2 — Reconstruct Context (Standalone Mode)

Skip this section if called from another workflow where variables are already set.

### Collect Playwright screenshots

Before building the page body, collect all screenshots from the evidence directory:

```bash
EVIDENCE_DIR="docs/$TICKET_KEY/evidence"
if [ -d "$EVIDENCE_DIR" ]; then
  PLAYWRIGHT_SCREENSHOTS=$(ls "$EVIDENCE_DIR"/*.png 2>/dev/null | xargs -I{} basename {})
fi
```

Store as `PLAYWRIGHT_SCREENSHOTS` — a newline-separated list of filenames.
If the directory is empty or missing, set `PLAYWRIGHT_SCREENSHOTS=""` and omit the screenshots section from the page.

### Load diagrams and Q&A from plan file

Before reconstructing context, read `docs/$TICKET_KEY/Plan.md` if it exists:

```bash
PLAN_FILE="docs/$TICKET_KEY/Plan.md"
if [ -f "$PLAN_FILE" ]; then
  # Extract diagrams section (everything under "## Architecture Diagrams")
  DIAGRAMS=$(awk '/^## Architecture Diagrams/,/^## [^A]/' "$PLAN_FILE" | grep -v '^## ')

  # Extract clarifications / USER_DECISIONS (everything under "## Clarifications")
  USER_DECISIONS=$(awk '/^## Clarifications/,/^## [^C]/' "$PLAN_FILE" | grep -v '^## ')
fi
```

Store the raw Mermaid diagram blocks as `DIAGRAMS` — they will be embedded in the Confluence page using the ADF Mermaid macro format (see SECTION 6A).

Store the extracted content as `USER_DECISIONS` — it will populate the **🙋 User Decisions** section of the page. If `USER_DECISIONS` is already set from the calling workflow, do not overwrite it.

If `TICKET_KEY` is empty and `$ARGUMENTS` contains a Jira key pattern (e.g. `PROJ-8`):

```yaml
Tool: mcp__claude_ai_Atlassian__getJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <resolved key from $ARGUMENTS>
```

Extract `STORY_TITLE`, `STORY_PERSONA`, `STORY_PRIORITY`, `LINKED_REQUIREMENTS`,
`ACCEPTANCE_CRITERIA`, `TEST_CASES`, `CODE_ARTIFACTS` from the ticket fields.

Set `TICKET_KEY`, `TICKET_URL`, `STORY_ID` from the ticket data.
Set `IMPLEMENTATION_PLAN`, `FILES_CHANGED`, test counts, `PR_URL` to `N/A` — they
are not recoverable from Jira alone unless previously posted as comments.

---

## SECTION 3 — Build the Thought Process Log

The thought process is the narrative Claude constructs during story execution.
It should be collected from the session's reasoning steps. If calling from another
workflow, pass `THOUGHT_PROCESS` as a pre-formatted markdown string.

**Format expected for `THOUGHT_PROCESS`:**

```markdown
### 🔍 Analysis
[What Claude read and understood from the ticket / codebase before planning]

### 🧠 Key Decisions Made
- **Decision 1:** [what was decided and why]
- **Decision 2:** [alternative considered, reason it was rejected]

### 🔄 Plan Iterations
[Describe if the plan was rejected or revised, and what changed]

### ⚠️ Challenges & Resolutions
- **Challenge:** [obstacle encountered during implementation]
  **Resolution:** [how it was resolved]

### 📐 Architecture Rationale
[Why the chosen file structure / patterns / data flow was selected]
```

If `THOUGHT_PROCESS` is not provided, construct it inline from session memory before
calling this skill. At minimum include the Analysis and Key Decisions sections.

---

## SECTION 3B — User Decisions Log

`USER_DECISIONS` captures the explicit answers the user gave during brainstorm
clarifying questions. These are ground-truth constraints that shaped the implementation.

**Format expected for `USER_DECISIONS`:**

```markdown
### 🙋 User Decisions — Clarifying Questions

| # | Question | User's Answer |
|---|----------|---------------|
| 1 | Are there any parts of this ticket you want to exclude or defer? | [answer] |
| 2 | Any technical constraints I should know about? | [answer] |
| 3 | What matters most here — speed, minimal changes, or the cleanest implementation? | [answer] |
| 4 | Is anything in the acceptance criteria unclear or ambiguous? | [answer] |

> These answers were collected before implementation began and directly shaped the
> implementation plan. They are the authoritative record of user intent.
```

If `USER_DECISIONS` is not set, write `N/A — no clarifying session recorded`.

---

## SECTION 3C — Development Journal

`DEVELOPMENT_JOURNAL` is the chronological session log — the authoritative record of how the story evolved. It records every significant event, blocker, user correction, scope change, and decision in order. This is what differentiates a living SDLC document from a static summary.

**Format expected for `DEVELOPMENT_JOURNAL`:**

```markdown
### Step 1 — [Phase name, e.g. "Jira Fetch & Context"]
- [What happened, what was loaded, what was decided]

### Step 2 — [Phase name]
- [Implementation events, TypeScript errors found and fixed, etc.]

### ⚠️ [Label] — [Short title for blockers, user corrections, scope changes]
**User feedback (mid-task):** "[Exact user quote if applicable]"
**Root cause:** [What went wrong]
**Resolution:** [What was done to fix it]
**Lesson:** [What should change in future]

### Step N — PR, Confluence, Jira
- [Final state — commits, PR link, Confluence, Jira comment]
```

**Rules:**
- Use `⚠️` prefix for any blocker, user correction, security incident, or scope change
- Capture exact user quotes for corrections — they are the authoritative record of intent
- Include "Lesson:" in warning entries so future executions learn from them
- If `DEVELOPMENT_JOURNAL` is not provided, reconstruct it from session memory before publishing

---

## SECTION 4 — Check for Existing Confluence Page

Search for an existing page for this story to avoid duplicates:

```yaml
Tool: mcp__claude_ai_Atlassian__searchConfluenceUsingCql
Args:
  cloudId: <CLOUD_ID>
  cql: "space = \"$CONFLUENCE_SPACE_KEY\" AND title = \"[$STORY_ID] $STORY_TITLE\" AND type = page"
  limit: 5
```

- If a page is found → store `CONFLUENCE_PAGE_ID` and `CONFLUENCE_PAGE_URL`.
  Proceed to **SECTION 5B — Update Existing Page**.
- If no page found → proceed to **SECTION 5A — Create New Page**.

---

## SECTION 5A — Create New Page

### Find or create the parent page for SDLC Story Docs

```yaml
Tool: mcp__claude_ai_Atlassian__searchConfluenceUsingCql
Args:
  cloudId: <CLOUD_ID>
  cql: "space = \"$CONFLUENCE_SPACE_KEY\" AND title = \"SDLC Story Executions\" AND type = page"
  limit: 1
```

If found, store `PARENT_PAGE_ID`. If not found, create the parent first:

```yaml
Tool: mcp__claude_ai_Atlassian__createConfluencePage
Args:
  cloudId: <CLOUD_ID>
  spaceKey: <CONFLUENCE_SPACE_KEY>
  title: "SDLC Story Executions"
  body: |
    <p>This page contains automatically generated documentation for each user story
    executed by the SDLC Story Executor workflow. Each child page records the full
    thought process, implementation decisions, test results, and traceability evidence
    for one story.</p>
```

Store returned page ID as `PARENT_PAGE_ID`.

### Create the story page

```yaml
Tool: mcp__claude_ai_Atlassian__createConfluencePage
Args:
  cloudId: <CLOUD_ID>
  spaceKey: <CONFLUENCE_SPACE_KEY>
  parentId: <PARENT_PAGE_ID>
  title: "[$STORY_ID] $STORY_TITLE"
  contentFormat: adf
  body: <PAGE_BODY from SECTION 6>
```

Store returned `id` as `CONFLUENCE_PAGE_ID` and `_links.webui` as `CONFLUENCE_PAGE_URL`.

---

## SECTION 5B — Update Existing Page

Fetch the current page version number first:

```yaml
Tool: mcp__claude_ai_Atlassian__getConfluencePage
Args:
  cloudId: <CLOUD_ID>
  pageId: <CONFLUENCE_PAGE_ID>
```

Store `version.number` as `CURRENT_VERSION`. Increment by 1 for `NEW_VERSION`.

```yaml
Tool: mcp__claude_ai_Atlassian__updateConfluencePage
Args:
  cloudId: <CLOUD_ID>
  pageId: <CONFLUENCE_PAGE_ID>
  title: "[$STORY_ID] $STORY_TITLE"
  contentFormat: adf
  body: <PAGE_BODY from SECTION 6>
  version: <NEW_VERSION>
```

---

## SECTION 6 — Page Body Template

**Page order MUST match this sequence exactly** — Story Overview → User Decisions → Development Journal → Thought Process → Implementation Plan → Files Changed → Requirements Coverage → Traceability Matrix → Test Results → Security Notes → Execution Summary → Playwright Evidence.

### 6.0 — Source every section from the real artifacts FIRST (mandatory)

Before assembling the ADF body, read each artifact on disk and transcribe its content into
the matching section. **Do not write the path — write what is inside it.** (See the
"Embed real content, NEVER local file paths" compulsory rule above.)

```bash
# Read the real artifacts — their CONTENT goes into the page, their PATHS never do.
PLAN_MD=$(cat "docs/$TICKET_KEY/Plan.md" 2>/dev/null)
TASKS_MD=$(cat "docs/$TICKET_KEY/tasks.md" 2>/dev/null)
TRACEABILITY_TABLE=${TRACEABILITY_TABLE:-$(cat "docs/$TICKET_KEY/traceability-report.md" 2>/dev/null)}
SECURITY_FINDINGS=${SECURITY_FINDINGS:-$(cat "docs/$TICKET_KEY/security-report.md" 2>/dev/null)}
TEST_SUMMARY_JSON=$(cat "docs/$TICKET_KEY/parallel-test-summary.json" 2>/dev/null)
CHECKS_SUMMARY_JSON=$(cat "docs/$TICKET_KEY/parallel-checks-summary.json" 2>/dev/null)
AUDITS_SUMMARY_JSON=$(cat "docs/$TICKET_KEY/parallel-audits-summary.json" 2>/dev/null)
```

- `$IMPLEMENTATION_PLAN` ← derive from `PLAN_MD` (the plan prose + phases), not the path.
- Test counts (`$PASSED`/`$TOTAL`/`$E2E_PASSED`/`$E2E_CHECKS`) ← parse from `TEST_SUMMARY_JSON`.
- `$TRACEABILITY_TABLE` ← the rendered matrix from the traceability report.
- `$SECURITY_FINDINGS` ← the bullet findings from the security report.
- Task breakdown from `TASKS_MD` ← fold into the Development Journal / Implementation Plan.

If a referenced artifact is genuinely absent, write a short human-readable note (e.g.
"No schema changes — migration step skipped") — never the file path, never "N/A" for the
three pre-flight-gated sections (security, traceability, screenshots).

Replace all `$VARIABLE` placeholders with actual values before publishing.

```
## 📋 Story Overview

| Field | Value |
|-------|-------|
| **Jira Ticket** | [$TICKET_KEY]($TICKET_URL) |
| **Title** | $STORY_TITLE |
| **Persona** | $STORY_PERSONA |
| **Priority** | $STORY_PRIORITY |
| **Branch** | `$BRANCH` |
| **Pull Request** | [PR — View on GitHub]($PR_URL) |
| **Execution Date** | $CURRENT_DATE |

---

## 🙋 User Decisions

[Note if brainstorm skill was not invoked — "These decisions were captured inline and reconstructed."]

| # | Question | Decision |
|---|----------|----------|
| 1 | Scope — exclude or defer anything? | $DECISION_1 |
| 2 | Technical constraints? | $DECISION_2 |
| 3 | Speed, minimal, or cleanest? | $DECISION_3 |
| 4 | AC ambiguity? | $DECISION_4 |

_These decisions directly shaped the implementation._

---

## 📓 Development Journal — Full Session Log

This section records every significant event, decision, correction, and user instruction
from the implementation session in chronological order. It is the authoritative record
of how this story evolved.

$DEVELOPMENT_JOURNAL

---

## 🧠 Claude's Thought Process

$THOUGHT_PROCESS

---

## 📐 Implementation Plan

$IMPLEMENTATION_PLAN

---

## 🗂️ Files Changed

| File | Action | Phase | Purpose |
|------|--------|-------|---------|
$FILES_CHANGED_TABLE

---

## 🔗 Requirements Coverage

**Linked Requirements:** $LINKED_REQUIREMENTS

$ACCEPTANCE_CRITERIA_TABLE

### Traceability Matrix

$TRACEABILITY_TABLE

---

## 🧪 Test Results

| Suite | Passed | Total | Status |
|-------|--------|-------|--------|
| Unit | $PASSED | $TOTAL | $UNIT_STATUS |
| E2E (Playwright) | $E2E_PASSED | $E2E_CHECKS | $E2E_STATUS |
| TypeScript | — | — | ✅ Zero errors |

---

## 🔒 Security Notes

**MANDATORY — pre-flight gate (Section 1.3) guarantees this is always populated.**

$SECURITY_FINDINGS

**Format expected for `SECURITY_FINDINGS` — bullet list (NOT a table):**

```markdown
- ✅ [Positive check — e.g. "PHI/PII compliance: only age_band shown, no DOB field"]
- ✅ [Positive check]
- ⚠️ [Finding with severity] — [description]. Fixed: [commit/action].
- ✅ [RBAC check]
- ✅ [Input validation check]
```

> ⛔ Never omit this section or write "N/A". The pre-flight gate in Section 1.3 blocks
> publish if `SECURITY_FINDINGS` is missing.

---

## 📊 Execution Summary

| Metric | Value |
|--------|-------|
| Model | claude-sonnet-4-6 |
| Execution Date | $CURRENT_DATE |
| Branch | `$BRANCH` |
| Commits | $COMMIT_RANGE |
| Phases | $PHASES_SUMMARY |
| Traceability Verified | ✅ All ACs mapped to tests |
| PR | [Open — $PR_URL]($PR_URL) |

---

## 📸 Playwright Evidence

**MANDATORY — pre-flight gate (Section 1.3) guarantees screenshots exist.**

Browser screenshots demonstrating the feature. For each PNG in `$PLAYWRIGHT_SCREENSHOTS`:

1. Upload via upload script (SECTION 6B) → get `fileId` UUID + `collectionName`
2. Emit bold caption paragraph: `**NN — [description]**`
3. Emit `mediaSingle` ADF node with `type: "file"`, `id: <fileId>`, `collection: <collectionName>`

> ⛔ Never omit this section. The pre-flight gate blocks publish if no PNGs exist.
> Screenshots go LAST — after Execution Summary, per the page order above.

*This page was auto-generated by the SDLC Story Executor. For corrections,
re-run `/jira-story-executor $TICKET_KEY` or update manually.*
```

### Building `$FILES_CHANGED_TABLE`

For each entry in `FILES_CHANGED`, format as a markdown table row with **4 columns** (File, Action, Phase, Purpose):

```
| `frontend/src/components/AuthQueue.tsx` | Modified | 1 | STATUS_BADGE for new status; wire in AssignReviewerPanel |
| `frontend/src/types/queue.types.ts` | Created | 1 | TypeScript types for queue data |
| `frontend/src/__tests__/assign-reviewer.test.ts` | Created | 2 | 12 unit tests — TC-006, TC-007 |
```

Phase column values: `1` = core feature, `2` = testing/evidence, `3` = UI additions after user review.

### Building `$ACCEPTANCE_CRITERIA_TABLE`

For each AC in `ACCEPTANCE_CRITERIA[]`, include the full criterion text — never just
the ID alone. Readers must understand what was verified without looking up the ticket.

```
| AC-001 — Assign Reviewer | Given an intake coordinator opens the PA request detail, when they select a reviewer and click Assign, then the reviewer name appears in the request queue row | ✅ SATISFIED | `frontend/src/components/ReviewerAssignPanel.tsx:88` |
| AC-002 — Add Note | Given a UM Nurse opens the request detail, when they enter a note and click Add Note, then the note is saved with timestamp and author role | ✅ SATISFIED | `frontend/src/api/notes/route.ts:31` |
```

Format: `| AC-XXX — <short title> | <full criterion text from Jira> | ✅/❌ status | file:line |`

### Computing status fields

```bash
[ "$PASSED" = "$TOTAL" ] && UNIT_STATUS="✅ All passed" || UNIT_STATUS="❌ $FAILED failed"
[ "$E2E_PASSED" = "$E2E_CHECKS" ] && E2E_STATUS="✅ All passed" || E2E_STATUS="❌ $E2E_FAILED failed"
[ -n "$PR_URL" ] && PR_STATUS="Open — $PR_URL" || PR_STATUS="Not created"
CURRENT_DATE=$(date '+%Y-%m-%d %H:%M %Z' 2>/dev/null || echo "$(date)")
```

---

## SECTION 6A — Embedding Mermaid Diagrams

**CRITICAL — Always use this format for any Mermaid diagram. Never use markdown
fenced code blocks (` ```mermaid ``` `) — they render as raw code in Confluence.**

When any section of the page body includes a flow diagram, sequence diagram, or
architecture diagram, replace the diagram with the following ADF extension node:

```json
{
  "type": "extension",
  "attrs": {
    "layout": "default",
    "extensionType": "com.atlassian.confluence.macro.core",
    "extensionKey": "confluence-mermaid-macro",
    "parameters": {
      "macroParams": {
        "theme":     { "value": "default" },
        "look":      { "value": "classic" },
        "alignment": { "value": "left" },
        "__bodyContent": {
          "value": "[{\"body\":\"<MERMAID_CODE_HERE>\",\"date\":<UNIX_TIMESTAMP_MS>}]"
        }
      },
      "macroMetadata": {
        "macroId":       { "value": "<unique-id-per-diagram>" },
        "schemaVersion": { "value": "1" },
        "placeholder": [
          {
            "type": "icon",
            "data": {
              "url": "https://confluence-mermaid.weweave.net/images/icon.svg"
            }
          }
        ],
        "title": "Mermaid diagram"
      }
    }
  }
}
```

**Rules:**

- Replace `<MERMAID_CODE_HERE>` with the diagram code, with all newlines escaped
  as `\\n` inside the JSON string.
- Replace `<UNIX_TIMESTAMP_MS>` with the current epoch time in milliseconds
  (e.g. `1750140000000`). Use a different value per diagram.
- Replace `<unique-id-per-diagram>` with a unique string per diagram on the page
  (e.g. `"macro-001"`, `"macro-002"`, `"macro-003"`).
- This node must be placed at the **top level** of the ADF `content` array —
  never nested inside a paragraph or other inline node.
- This requires `contentFormat: adf` on the `createConfluencePage` /
  `updateConfluencePage` call (already set in Sections 5A and 5B).

**Example — a simple flowchart node:**

```json
{
  "type": "extension",
  "attrs": {
    "layout": "default",
    "extensionType": "com.atlassian.confluence.macro.core",
    "extensionKey": "confluence-mermaid-macro",
    "parameters": {
      "macroParams": {
        "theme":     { "value": "default" },
        "look":      { "value": "classic" },
        "alignment": { "value": "left" },
        "__bodyContent": {
          "value": "[{\"body\":\"flowchart TD\\n    A([Start]) --> B[Process]\\n    B --> C{Decision?}\\n    C -->|Yes| D([Done])\\n    C -->|No| B\",\"date\":1750140000000}]"
        }
      },
      "macroMetadata": {
        "macroId":       { "value": "macro-001" },
        "schemaVersion": { "value": "1" },
        "placeholder": [
          {
            "type": "icon",
            "data": {
              "url": "https://confluence-mermaid.weweave.net/images/icon.svg"
            }
          }
        ],
        "title": "Mermaid diagram"
      }
    }
  }
}
```

**Prerequisite:** The **Mermaid Charts & Diagrams for Confluence** app by weweave
must be installed in the Confluence instance. If diagrams show "Error loading the
extension", ask the Confluence admin to install it from the Atlassian Marketplace.

---

## SECTION 6B — Embedding PNG / Screenshot Images

**NEVER use markdown `![]()` syntax, `type: "external"` media nodes, or GitHub URLs.**
All screenshots are uploaded directly to Confluence using `scripts/upload-screenshots.sh`.

---

### Step 1 — Run the upload script

This must run **after** the Confluence page is created (you need `CONFLUENCE_PAGE_ID`).

```bash
# From project root
bash agent-sdlc/skills/confluence/scripts/upload-screenshots.sh \
  "$CONFLUENCE_PAGE_ID" \
  "docs/$TICKET_KEY/evidence"
```

Output — one line per uploaded file (`filename fileId collectionName`):

```
01-login.png e13bd3d8-a1ed-4195-8495-0c495a5bc280 contentId-997687299
02-detail.png 83b5c037-4ad4-4d92-bf31-eebf81899fc0 contentId-997687299
```

> ⚠️ **The `fileId` UUID is required for ADF `mediaSingle` nodes — NOT the `attXXX` content ID.**
> Using `attXXX` produces `UNKNOWN_MEDIA_ID` and images do not render.
> Using `collection: ""` also breaks rendering — always use the `collectionName` from the script.

Parse into maps of `filename → fileId` and `filename → collectionName`:

```bash
declare -A FILE_IDS COLLECTIONS
while IFS=' ' read -r FNAME FID COL; do
  FILE_IDS["$FNAME"]="$FID"
  COLLECTIONS["$FNAME"]="$COL"
done < <(bash agent-sdlc/skills/confluence/scripts/upload-screenshots.sh \
  "$CONFLUENCE_PAGE_ID" "docs/$TICKET_KEY/evidence")
```

The script reads `CONFLUENCE_TOKEN`, `CONFLUENCE_USER_EMAIL`, and `JIRA_SPACE_URL`
from `.env` automatically — no extra config needed.

### Step 2 — Embed via `type: "file"` ADF node

For each `filename → fileId + collectionName` pair from Step 1, emit a bold caption
paragraph followed by the `mediaSingle` node:

```json
{
  "type": "paragraph",
  "content": [
    {
      "type": "text",
      "text": "NN — [descriptive caption]",
      "marks": [{ "type": "strong" }]
    }
  ]
},
{
  "type": "mediaSingle",
  "attrs": { "layout": "center" },
  "content": [
    {
      "type": "media",
      "attrs": {
        "type": "file",
        "id": "<FILE_ID_UUID>",
        "collection": "<COLLECTION_NAME>",
        "width": 1280,
        "height": 720
      }
    }
  ]
}
```

**Rules:**
- `id` = the `fileId` UUID from the upload script output (e.g. `e13bd3d8-a1ed-...`). **NEVER use `attXXX`.**
- `collection` = the `collectionName` from the upload script (e.g. `contentId-997687299`). **NEVER use `""`.**
- Caption goes BEFORE the image (bold paragraph).
- One `mediaSingle` node per image. Never nest multiple images in one node.
- Place each node at the **top level** of the ADF `content` array.
- If the script prints `SKIP <filename>` to stderr, omit that image — do not fall back to external URLs.

**Prerequisites:** `.env` must contain `CONFLUENCE_TOKEN` and `CONFLUENCE_USER_EMAIL`.
If missing, the script exits with a clear error message listing which vars to add.

---

## SECTION 7 — Comment Confluence Link on Jira Ticket

After the page is created or updated, post the Confluence URL as a comment on the Jira ticket.

**IMPORTANT:** Use ADF `body` format — NOT a markdown string. Markdown `[text](url)` does not
render as clickable links in Jira. Use `text` nodes with `link` marks as shown below.

```yaml
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
  body:
    type: doc
    version: 1
    content:
      - type: heading
        attrs:
          level: 3
        content:
          - type: text
            text: "📄 Confluence Documentation Published"
      - type: paragraph
        content:
          - type: text
            text: "The full story execution summary — including Claude's thought process, implementation decisions, test results, and traceability evidence — has been published to Confluence."
      - type: paragraph
        content:
          - type: text
            text: "📖 View Confluence Page: "
          - type: text
            text: "$CONFLUENCE_PAGE_URL"
            marks:
              - type: link
                attrs:
                  href: "$CONFLUENCE_PAGE_URL"
      - type: bulletList
        content:
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "🧠 Claude's analysis and key architectural decisions"
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "📐 Implementation plan (approved version)"
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "🗂️ All files created / modified with rationale"
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "🔗 Acceptance criteria verification (AC-by-AC)"
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "🧪 Test results (unit + E2E + backend)"
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "📸 Playwright evidence screenshots (always present)"
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "📊 Traceability matrix (all ACs verified)"
          - type: listItem
            content:
              - type: paragraph
                content:
                  - type: text
                    text: "🔒 Security report (OWASP + PHI/PII + RBAC)"
      - type: paragraph
        content:
          - type: text
            text: "🔀 GitHub Pull Request: "
          - type: text
            text: "$PR_URL"
            marks:
              - type: link
                attrs:
                  href: "$PR_URL"
```

Replace `$CONFLUENCE_PAGE_URL` and `$PR_URL` with actual URLs before calling the tool.
Omit the GitHub paragraph if `$PR_URL` is `N/A` or not yet created.
The `link` mark on the text node renders as a real hyperlink in Jira.

Store `CONFLUENCE_PAGE_URL` in the session for the calling workflow to reference in
the PR body or final summary report.

---

## SECTION 7B — Add Remote Links to Jira Ticket (Clickable Link Panel)

After posting the comment, register BOTH URLs as **remote links** on the Jira ticket.
Remote links appear in the **Links panel** on the Jira issue view — visible at a glance
without opening comments. Use `mcp__claude_ai_Atlassian__fetch` for each POST.

### Add Confluence remote link

```yaml
Tool: mcp__claude_ai_Atlassian__fetch
Args:
  url: "$JIRA_SPACE_URL/rest/api/3/issue/$TICKET_KEY/remotelink"
  method: POST
  headers:
    Content-Type: application/json
  body: |
    {
      "globalId": "confluence-$TICKET_KEY",
      "application": {
        "type": "com.atlassian.confluence",
        "name": "Confluence"
      },
      "relationship": "documentation",
      "object": {
        "url": "$CONFLUENCE_PAGE_URL",
        "title": "📄 Confluence: [$STORY_ID] $STORY_TITLE",
        "summary": "SDLC execution summary — traceability, security, Playwright evidence, test results"
      }
    }
```

### Add GitHub PR remote link

Skip this call if `$PR_URL` is `N/A` or not yet created.

```yaml
Tool: mcp__claude_ai_Atlassian__fetch
Args:
  url: "$JIRA_SPACE_URL/rest/api/3/issue/$TICKET_KEY/remotelink"
  method: POST
  headers:
    Content-Type: application/json
  body: |
    {
      "globalId": "github-pr-$TICKET_KEY",
      "application": {
        "type": "com.github",
        "name": "GitHub"
      },
      "relationship": "implemented in",
      "object": {
        "url": "$PR_URL",
        "title": "🔀 GitHub PR: $BRANCH",
        "summary": "Pull request implementing $TICKET_KEY — $STORY_TITLE"
      }
    }
```

> **Why remote links?** They create clickable chips in the Jira Links section visible
> to all reviewers without opening the comments thread. `globalId` prevents duplicates
> on re-runs — Jira upserts instead of creating a second link.

---

## SECTION 7C — Post-Publish Verification

Run this **after** Sections 7 and 7B complete. Confirms every artifact published
in this workflow is reachable and rendered correctly before reporting success.
**Fail loudly on any check — never silently pass a broken publish.**

---

### CHECK 1 — Confluence page is reachable

Verify the page URL returns HTTP 200. Uses `CONFLUENCE_TOKEN` and
`CONFLUENCE_USER_EMAIL` from `.env` for Basic auth.

```bash
AUTH=$(printf '%s:%s' "$CONFLUENCE_USER_EMAIL" "$CONFLUENCE_TOKEN" | base64)
HTTP_STATUS=$(curl -sf -o /dev/null -w "%{http_code}" \
  -H "Authorization: Basic $AUTH" \
  "$CONFLUENCE_PAGE_URL")

if [ "$HTTP_STATUS" != "200" ]; then
  echo "❌ CHECK 1 FAILED: Confluence page returned HTTP $HTTP_STATUS"
  echo "   URL: $CONFLUENCE_PAGE_URL"
  echo "   Verify CONFLUENCE_TOKEN and CONFLUENCE_USER_EMAIL in .env"
  exit 1
fi
echo "✅ CHECK 1 PASSED: Confluence page reachable (HTTP 200)"
```

---

### CHECK 2 — Screenshots are embedded (mediaSingle nodes present)

Fetch the page body in ADF format and confirm at least one `mediaSingle` node
exists with a non-empty `id` field. An empty `id` or missing node means the
upload script output was not correctly wired into the ADF body.

```yaml
Tool: mcp__claude_ai_Atlassian__getConfluencePage
Args:
  cloudId: <CLOUD_ID>
  pageId: <CONFLUENCE_PAGE_ID>
```

Parse the returned ADF body:

```python
import json, sys

page = <response from getConfluencePage>
body = page.get("body", {}).get("atlas_doc_format", {}).get("value", "{}")
adf = json.loads(body) if isinstance(body, str) else body

def find_nodes(node, node_type, results=None):
    if results is None:
        results = []
    if isinstance(node, dict):
        if node.get("type") == node_type:
            results.append(node)
        for child in node.get("content", []):
            find_nodes(child, node_type, results)
    return results

media_singles = find_nodes(adf, "mediaSingle")
media_nodes   = find_nodes(adf, "media")

# Check that each media node has a non-empty UUID id (not attXXX)
broken = [n for n in media_nodes
          if not n.get("attrs", {}).get("id")
          or n["attrs"]["id"].startswith("att")]

if not media_singles:
    print("❌ CHECK 2 FAILED: No mediaSingle nodes found in page ADF.")
    print("   Screenshots were not embedded. Re-run upload-screenshots.sh")
    print("   and rebuild the page body with the correct fileId UUIDs.")
    sys.exit(1)

if broken:
    print(f"❌ CHECK 2 FAILED: {len(broken)} media node(s) have missing or")
    print("   attXXX ids — they will show UNKNOWN_MEDIA_ID or blank in Confluence.")
    for n in broken:
        print(f"   id={n.get('attrs',{}).get('id','<empty>')}")
    print("   Fix: use the fileId UUID from upload-screenshots.sh output,")
    print("   not the attXXX content ID.")
    sys.exit(1)

print(f"✅ CHECK 2 PASSED: {len(media_singles)} screenshot(s) embedded with valid fileId UUIDs")
```

---

### CHECK 3 — Jira comment contains clickable links to BOTH the Confluence page AND the PR

Fetch the most recent comment on the Jira ticket and confirm that **both** the
Confluence page URL **and** the PR URL (when `$PR_URL` is set) are present as ADF
`link` marks — not as plain text. Plain text URLs do not create hyperlinks in Jira;
only ADF `link` marks do. This is the hard gate from the COMPULSORY rules at the top
of this skill: if either required URL is missing, or appears as plain text rather than
inside a `link` mark, this check FAILS — re-post the Section 7 comment and re-run.

```bash
AUTH=$(printf '%s:%s' "$CONFLUENCE_USER_EMAIL" "$CONFLUENCE_TOKEN" | base64)
COMMENT_BODY=$(curl -sf \
  -H "Authorization: Basic $AUTH" \
  -H "Content-Type: application/json" \
  "$JIRA_SPACE_URL/rest/api/3/issue/$TICKET_KEY/comment?orderBy=-created&maxResults=1")

# Verify BOTH the Confluence page URL and the PR URL (when set) appear inside ADF
# link marks in the latest comment — not merely as plain text anywhere in the body.
HAS_LINK=$(echo "$COMMENT_BODY" | CONFLUENCE_PAGE_URL="$CONFLUENCE_PAGE_URL" PR_URL="$PR_URL" python3 -c "
import sys, json, os

conf_url = os.environ.get('CONFLUENCE_PAGE_URL', '')
pr_url   = os.environ.get('PR_URL', '')
pr_required = bool(pr_url) and pr_url != 'N/A'

data = json.load(sys.stdin)
comments = data.get('comments', [])
if not comments:
    print('no_comments')
    sys.exit(0)

body = comments[-1].get('body', {})

# Collect every href that appears inside an ADF 'link' mark.
link_hrefs = []
def walk(node):
    if isinstance(node, dict):
        for mark in node.get('marks', []) or []:
            if isinstance(mark, dict) and mark.get('type') == 'link':
                href = mark.get('attrs', {}).get('href')
                if href:
                    link_hrefs.append(href)
        for child in node.get('content', []) or []:
            walk(child)
    elif isinstance(node, list):
        for child in node:
            walk(child)
walk(body)

body_str = json.dumps(body)

def linked(url):
    return any(url in h for h in link_hrefs)

problems = []
# Confluence page link is always required.
if not linked(conf_url):
    if conf_url and conf_url in body_str:
        problems.append('confluence_plaintext')
    else:
        problems.append('confluence_missing')
# PR link is required only when PR_URL is set.
if pr_required and not linked(pr_url):
    if pr_url in body_str:
        problems.append('pr_plaintext')
    else:
        problems.append('pr_missing')

print('found' if not problems else ('problems:' + ','.join(problems)))
")

case "$HAS_LINK" in
  found)
    echo "✅ CHECK 3 PASSED: Jira comment contains clickable link marks for the Confluence page${PR_URL:+ and the PR}"
    ;;
  no_comments)
    echo "❌ CHECK 3 FAILED: No comments found on $TICKET_KEY"
    echo "   Section 7 may not have run. Re-run /confluence $TICKET_KEY"
    exit 1
    ;;
  problems:*)
    echo "❌ CHECK 3 FAILED: The latest Jira comment is missing one or more required clickable links."
    case "$HAS_LINK" in
      *confluence_missing*) echo "   - Confluence page URL is absent from the comment entirely." ;;
      *confluence_plaintext*) echo "   - Confluence page URL appears as PLAIN TEXT, not inside an ADF link mark." ;;
    esac
    case "$HAS_LINK" in
      *pr_missing*) echo "   - PR URL (\$PR_URL is set) is absent from the comment entirely." ;;
      *pr_plaintext*) echo "   - PR URL appears as PLAIN TEXT, not inside an ADF link mark." ;;
    esac
    echo "   Root cause: the addCommentToJiraIssue call used a markdown string or omitted a URL"
    echo "   instead of ADF \`text\` nodes with \`link\` marks. Re-post the Section 7 comment with"
    echo "   BOTH the Confluence page URL and (when set) the PR URL wrapped in link marks, then re-run CHECK 3."
    exit 1
    ;;
  *)
    echo "❌ CHECK 3 FAILED: Unable to verify links in the Jira comment. Re-check Section 7."
    exit 1
    ;;
esac
```

---

### CHECK 4 — Remote links are registered on the Jira ticket

Call `getJiraIssueRemoteIssueLinks` and confirm both the Confluence page link
and the GitHub PR link (if `$PR_URL` is set) appear in the Links panel.

```yaml
Tool: mcp__claude_ai_Atlassian__getJiraIssueRemoteIssueLinks
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
```

Validate the response:

```python
import json, sys

links = <response from getJiraIssueRemoteIssueLinks>
global_ids = {l.get("globalId") for l in links}

missing = []
if f"confluence-{TICKET_KEY}" not in global_ids:
    missing.append(f"confluence-{TICKET_KEY}  (Confluence page link)")
if PR_URL and PR_URL != "N/A" and f"github-pr-{TICKET_KEY}" not in global_ids:
    missing.append(f"github-pr-{TICKET_KEY}   (GitHub PR link)")

if missing:
    print("❌ CHECK 4 FAILED: The following remote links are not registered:")
    for m in missing:
        print(f"   - {m}")
    print("   Re-run Section 7B to register them.")
    sys.exit(1)

print(f"✅ CHECK 4 PASSED: {len(links)} remote link(s) registered on {TICKET_KEY}")
```

---

### CHECK 5 — No local file-path references leaked into the page (hard gate) ⛔

Fetch the published page ADF and confirm it contains **no `docs/...`, `frontend/...`,
`backend/...`, `supabase/...`, or `*.md`/`*.json` artifact-path references used as content
pointers.** This enforces the "Embed real content, NEVER local file paths" compulsory rule.
The only place a `frontend/...`/`backend/...` path may appear is inside the **Files Changed**
table or a `file:line` evidence cell — the scanner allows those and flags everything else.

```yaml
Tool: mcp__claude_ai_Atlassian__getConfluencePage
Args:
  cloudId: <CLOUD_ID>
  pageId: <CONFLUENCE_PAGE_ID>
```

```python
import json, re, sys

page = <response from getConfluencePage>
body = page.get("body", {}).get("atlas_doc_format", {}).get("value", "{}")
adf = json.loads(body) if isinstance(body, str) else body

# A "leaked path" = a reference to a project artifact file presented as a pointer,
# e.g. "Plan: docs/ICSCP-67/Plan.md" or "docs/ICSCP-67/parallel-test-summary.json".
LEAK = re.compile(
    r'(docs/[A-Z]+-\d+/[^\s)]+)'                       # docs/ICSCP-67/anything
    r'|((?:^|\s)(?:supabase)/[^\s)]+\.(?:sql))'        # bare supabase/*.sql pointers
    r'|([A-Za-z0-9_./-]+/[A-Za-z0-9_-]+\.(?:md|json))' # any path ending .md/.json
)

# Cells of the Files Changed table and file:line evidence are legitimate — collect
# text that lives inside table cells so we can exclude code-style file references there.
def collect_text(node, out):
    if isinstance(node, dict):
        if node.get("type") == "text":
            out.append(node.get("text", ""))
        for c in node.get("content", []) or []:
            collect_text(c, out)
    elif isinstance(node, list):
        for c in node:
            collect_text(c, out)

texts = []
collect_text(adf, texts)

leaks = []
for t in texts:
    for m in LEAK.finditer(t):
        hit = m.group(0).strip()
        # Allow source-file paths that are clearly "what changed" (no .md/.json artifact),
        # block any docs/ artifact path and any .md/.json pointer.
        if re.search(r'\.(md|json)$', hit) or hit.startswith("docs/"):
            leaks.append(hit)

if leaks:
    print("❌ CHECK 5 FAILED: the page references local artifact file paths instead of")
    print("   embedding their content. Read each file and inline its rendered content.")
    for l in sorted(set(leaks)):
        print(f"   - leaked path: {l}")
    print("   Fix: replace every path with the actual Plan / tasks / test / traceability /")
    print("   security content (SECTION 6.0), then rebuild and re-publish the page.")
    sys.exit(1)

print("✅ CHECK 5 PASSED: no local file-path references — all content is embedded")
```

---

### Verification Summary

After all five checks pass, print:

```
════════════════════════════════════════════════════
  Post-Publish Verification — PASSED ✅
════════════════════════════════════════════════════

  CHECK 1  Confluence page reachable          ✅
  CHECK 2  Screenshots embedded (N images)    ✅
  CHECK 3  Jira comment link clickable        ✅
  CHECK 4  Remote links registered (N links)  ✅
  CHECK 5  No leaked file paths (content embedded) ✅

  Confluence : $CONFLUENCE_PAGE_URL
  Jira       : $TICKET_URL
  PR         : $PR_URL
════════════════════════════════════════════════════
```

If any check fails, stop and show the exact failure message. Do not report
success until all five checks pass.

---

## SECTION 8 — Return to Caller

If this skill was invoked from another workflow, emit the following values so the
caller can include them in its final summary:

```text
CONFLUENCE_PAGE_URL = <the page URL>
CONFLUENCE_PAGE_ID  = <the page ID>
```

Print to the console:

```
✅ Confluence page published: $CONFLUENCE_PAGE_URL
   Jira comment posted on: $TICKET_KEY
```

---

## HOW TO CALL THIS FROM ANOTHER COMMAND FILE

Add the following block at the point in your workflow where the story execution is
complete (typically after STEP 8 — Create Pull Request):

```markdown
### N.X — Publish to Confluence

Invoke the `confluence` skill to document the full execution:

Set the following variables before invoking:
- `THOUGHT_PROCESS` — build from the session's reasoning steps (see Section 3 format)
- All other variables (`TICKET_KEY`, `STORY_TITLE`, `PR_URL`, test counts, etc.)
  are already set from prior steps in this workflow

Then invoke:

> "Run the confluence command to publish the story execution summary for $TICKET_KEY.
> Variables TICKET_KEY, STORY_ID, STORY_TITLE, STORY_PERSONA, STORY_PRIORITY,
> IMPLEMENTATION_PLAN, FILES_CHANGED, PASSED, TOTAL, E2E_PASSED, E2E_CHECKS,
> PR_URL, BRANCH, TRACEABILITY_TABLE, LINKED_REQUIREMENTS, ACCEPTANCE_CRITERIA,
> SECURITY_FINDINGS, and THOUGHT_PROCESS are already set."

Or using the Skill tool:
- skill name: `"confluence"`
- argument: `"$TICKET_KEY"`

After it returns, `CONFLUENCE_PAGE_URL` is available to embed in the PR body or
final summary report.
```

---

## ERROR HANDLING

### Confluence space not found

```
{"message": "No space found with key ENG"}
```

→ Verify `CONFLUENCE_SPACE_KEY` in `.env`. Run:

```yaml
Tool: mcp__claude_ai_Atlassian__getConfluenceSpaces
Args:
  cloudId: <CLOUD_ID>
  limit: 50
```

List available spaces and update `.env` with the correct key.

### Page version conflict (409)

→ Re-fetch the current version number and retry the update with the correct version.
   The `updateConfluencePage` call in SECTION 5B handles this — always fetch fresh
   before updating.

### Atlassian MCP auth expired

→ Re-authenticate via Claude Code MCP settings. Session tokens expire periodically.

### Missing `THOUGHT_PROCESS` variable

→ Construct it inline from session memory before invoking. At minimum write:

```markdown
### 🔍 Analysis
[Summarize what was read from the Jira ticket and codebase]

### 🧠 Key Decisions Made
- [List the 3–5 most significant decisions made during implementation]
```

Do not skip the section — an empty thought process defeats the purpose of this document.

### Upload script fails: "CONFLUENCE_USER_EMAIL not set"

→ Add `CONFLUENCE_USER_EMAIL=<your-atlassian-account-email>` to `.env`.
  Atlassian API tokens use Basic auth (`email:token` base64-encoded) — the email is required.

### Upload script fails: curl error 401

→ Token or email is wrong. Verify `CONFLUENCE_TOKEN` is a current API token from
  `https://id.atlassian.net/manage-profile/security/api-tokens` and `CONFLUENCE_USER_EMAIL`
  matches the account that owns the token.

### Screenshots show "[Image #1] — couldn't generate a preview"

→ You used `type: "external"` or a GitHub URL. Fix:
   1. Upload the PNG via `upload-screenshots.sh` (SECTION 6B)
   2. Use the `fileId` UUID in a `type: "file"` ADF `media` node with the correct `collectionName`
   Never use GitHub URLs or `type: "external"` for screenshots.

### Screenshots uploaded but show blank / "UNKNOWN_MEDIA_ID"

→ You used the `attXXX` content ID instead of the `fileId` UUID, or used `collection: ""`.
   Fix:
   1. Re-read the upload script output — the second column is the `fileId` UUID (e.g. `e13bd3d8-...`)
   2. The third column is the `collectionName` (e.g. `contentId-997687299`)
   3. Update the `mediaSingle` ADF nodes with the correct `id` and `collection` values
   If you already uploaded but lost the output, fetch attachment details via REST API v2
   (v1 `extensions` does NOT contain `fileId` or `collectionName`):
   ```bash
   # Construct auth header first
   AUTH=$(echo -n "${CONFLUENCE_USER_EMAIL}:${CONFLUENCE_TOKEN}" | base64)

   # v2 API returns fileId as a top-level field
   curl -sf -H "Authorization: Basic $AUTH" \
     "$JIRA_SPACE_URL/wiki/api/v2/attachments?pageId=$PAGE_ID" \
     | python3 -c "
import sys, json
d = json.load(sys.stdin)
for r in d['results']:
    file_id = r.get('fileId') or 'NULL'
    # collectionName is never in the public API — always derived as contentId-{pageId}
    collection = f'contentId-{\"$PAGE_ID\"}'
    print(r['title'], file_id, collection)
"
   ```
   Note: `collectionName` (`contentId-{pageId}`) is deterministic — always derived from
   `PAGE_ID`, never returned by any public Confluence REST endpoint.

### CHECK 5 fails — page shows `docs/$KEY/...` paths instead of content

→ A section was filled with a file-path pointer (e.g. `Plan: docs/ICSCP-67/Plan.md`)
  instead of the artifact's content. Fix per SECTION 6.0: `cat` each referenced file,
  transcribe its substance into the matching ADF section (Plan prose, tasks list, test
  table, traceability matrix, security bullets), remove every `docs/.../*.md|*.json`
  reference, then rebuild and re-publish. The reader has no repo access — paths are dead.

### Mermaid diagrams not rendering ("Error loading the extension")

→ The **Mermaid Charts & Diagrams for Confluence** app by weweave is not installed.
   Ask the Confluence admin to install it from the Atlassian Marketplace by searching
   for "Mermaid Charts & Diagrams for Confluence". Once installed, diagrams render
   automatically with no page changes required.
---

## Next Step

Confluence doc published and Jira comment added. Suggest to the user:

> **Step 12 of 12 — Done ✅**
> Story `$TICKET_KEY` is complete. All evidence is in `docs/$TICKET_KEY/` and published to Confluence.
> 
> Next story: run `/jira-context <NEXT_TICKET_KEY>` to start the cycle again.
