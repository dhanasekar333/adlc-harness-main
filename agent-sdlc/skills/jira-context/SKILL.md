---
name: jira-context
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Fetch full detail for one or more Jira tickets via the Atlassian MCP and return a structured context object for downstream skills (plan, implement, traceability). Enforces cross-project link hygiene. Triggers on \"/jira-context\", \"fetch CAT-8\", \"get the next open ticket\", \"load ticket context\", \"fetch and implement\"."
---

# Jira Fetch Ticket

Fetch full detail for one or more Jira tickets and return a structured context object
ready for use by downstream skills (plan, implement, traceability check, etc.).
Uses the Atlassian MCP — no curl, no API tokens, no manual auth setup required.

## ⛔ COMPULSORY — Cross-project link hygiene (cannot be skipped)

These rules are mandatory for every run that touches a Jira ticket:

1. **Never create issue links to another project's board.** Only link work items
   within the current project (key = `JIRA_PROJECT_KEY`). Do not call
   `createIssueLink` to issues whose key prefix differs from the current project.
2. **Never write a bare `LETTERS-NUMBER` token** (e.g. `AC-1`, `AC-2`) in a Jira
   comment or description. Jira auto-links them to real issues that happen to share
   that key in another project. Use non-colliding prose instead: `Criterion 1`,
   `AC #1`. Keep machine IDs like `criteria_id` internal to artifacts, not in Jira text.
3. **On fetch, audit existing links.** When loading ticket context, inspect
   `issuelinks` and flag any whose key prefix ≠ `JIRA_PROJECT_KEY` as
   `cross_project_links`. Offer to remove them. The Atlassian MCP has no delete-link
   tool — delete via REST using `.env` creds:

   ```bash
   curl -u "$CONFLUENCE_USER_EMAIL:$CONFLUENCE_TOKEN" -X DELETE \
     "$JIRA_SPACE_URL/rest/api/3/issueLink/<linkId>"   # 204 = removed
   ```
   (Atlassian API tokens are account-wide, so the Confluence token authenticates Jira.)

**Usage:**
```
/jira-context                 → Fetch next unprocessed open ticket (lowest number)
/jira-context CAT-8          → Fetch specific ticket by full key
/jira-context 8              → Shorthand — resolves to $JIRA_PROJECT_KEY-8
/jira-context --all          → Fetch all open tickets, return list of context objects
/jira-context --dry-run      → Show which ticket would be fetched, without calling Jira
```

Arguments: `$ARGUMENTS`

---

## STEP 1 — Load Configuration

Load Jira config from `.env` at project root:

```bash
if [ -f .env ]; then
  export $(grep -E '^JIRA_(PROJECT_KEY|SPACE_URL)=' .env | xargs)
fi

echo "JIRA_PROJECT_KEY = ${JIRA_PROJECT_KEY:-❌ NOT SET}"
echo "JIRA_SPACE_URL   = ${JIRA_SPACE_URL:-❌ NOT SET}"
```

Required `.env` entries (never commit to git — see `.env.example`):

```bash
JIRA_PROJECT_KEY=CAT
JIRA_SPACE_URL=https://your-org.atlassian.net
```

If either variable is missing, stop and tell the user:
> **Action required:** Add the missing `JIRA_*` variables to your `.env` file.
> See `.env.example` for the full template.

---

## STEP 2 — Verify Atlassian MCP

Before any Jira call, confirm the MCP is connected:

```
Tool: mcp__claude_ai_Atlassian__atlassianUserInfo
```

**On failure** ("tool not found" or auth error), stop and tell the user:
> **Action required:** The Atlassian MCP is not connected.
> Go to Claude Code settings → MCP servers → add `https://mcp.atlassian.com/v1/mcp`.
> Authenticate once, then re-run this command.

**On success:**
- Store `accountId` from the response as `CURRENT_USER_ACCOUNT_ID`

Then resolve the correct cloud instance:

```
Tool: mcp__claude_ai_Atlassian__getAccessibleAtlassianResources
```

Select the resource whose URL matches `JIRA_SPACE_URL`. Store its `id` as `CLOUD_ID`.

If no matching resource is found, stop:
> **Action required:** No Atlassian resource matches `JIRA_SPACE_URL`.
> Check the value in your `.env` and ensure you have access to that site.

---

## STEP 3 — Resolve Ticket Key from Arguments

Read `JIRA_PROJECT_KEY` from STEP 1.

Normalize `$ARGUMENTS` to a full Jira issue key:

```
""                    → empty — will auto-select next open ticket in STEP 4
"8"                   → prefix with JIRA_PROJECT_KEY → "CAT-8"
"cat-8"               → uppercase                    → "CAT-8"
"CAT-8"               → use as-is
"execute ticket 8"    → extract trailing number → "8" → "CAT-8"
"--all"               → no key; fetch all open tickets
"--dry-run"           → no key; show plan and stop
```

Store result as `TICKET_KEY` (e.g. `CAT-8`) or `"--all"` / `"--dry-run"`.

---

## STEP 4 — Fetch Open Tickets via JQL

```
Tool: mcp__claude_ai_Atlassian__searchJiraIssuesUsingJql
Args:
  cloudId: <CLOUD_ID>
  jql: "project = <JIRA_PROJECT_KEY> AND statusCategory != Done ORDER BY key ASC"
  fields: ["summary", "description", "status", "labels", "assignee", "priority", "issuetype", "subtasks", "attachment"]
  maxResults: 100
```

Save results as `jira_tickets`.

**If `--dry-run`:**
- Print which ticket would be selected (lowest key whose comments lack `✅ All requirements verified and tests passed`)
- Stop here — make no further calls.

**If `TICKET_KEY` is set:**
- Verify the key exists in `jira_tickets`. If not, stop:
  > **Error:** Ticket `TICKET_KEY` not found or already Done. Check the key and your JQL permissions.
- Set `TARGET_KEYS = [TICKET_KEY]`

**If `--all`:**
- Collect all tickets from `jira_tickets`
- Sort numerically ascending by ticket number
- Set `TARGET_KEYS = [all keys]`

**If empty argument:**
- Filter tickets whose comments do NOT contain `✅ All requirements verified and tests passed`
- Pick the lowest-numbered remaining ticket
- Set `TARGET_KEYS = [that one key]`

---

## STEP 5 — Fetch Full Ticket Detail

For each key in `TARGET_KEYS`, run the following and build a context object.

### 5.1 — Fetch main issue

```
Tool: mcp__claude_ai_Atlassian__getJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
```

### 5.2 — Extract fields

Parse `fields` from the response:

| Field | Source | Variable |
|-------|--------|----------|
| Ticket key | `key` | `TICKET_KEY` |
| Story ID | summary prefix `[US-XXX]` or `Story ID:` in description or label | `STORY_ID` |
| Title | `fields.summary` | `STORY_TITLE` |
| Persona | "As a …" or "Persona:" block in description ADF | `STORY_PERSONA` |
| Priority | `fields.priority.name` | `STORY_PRIORITY` |
| Issue type | `fields.issuetype.name` | `ISSUE_TYPE` |
| Status | `fields.status.name` | `TICKET_STATUS` |
| Labels | `fields.labels[]` | `LABELS[]` |
| Assignee | `fields.assignee.accountId` | `ASSIGNEE_ACCOUNT_ID` |

Parse ADF text nodes in `fields.description` for:
- **Functional / Non-Functional / Business Requirements** (FR-XXX, NFR-XXX, BR-XXX IDs) → `LINKED_REQUIREMENTS[]`
- **Acceptance Criteria** (AC-XXX blocks or "Given / When / Then" sections) → `ACCEPTANCE_CRITERIA[]`
- **Test Cases** (TC-XXX entries) → `TEST_CASES[]`
- **Code artifact hints** (file paths under "Implementation" or "Files" sections) → `CODE_ARTIFACTS[]`

### 5.3 — Fetch subtasks

If `fields.subtasks[]` is non-empty, fetch each subtask for granular AC / TC items:

```
Tool: mcp__claude_ai_Atlassian__searchJiraIssuesUsingJql
Args:
  cloudId: <CLOUD_ID>
  jql: "parent = <TICKET_KEY> ORDER BY key ASC"
  fields: ["summary", "description", "issuetype", "status"]
```

Merge any additional AC/TC/FR items found in subtasks into the parent arrays.

### 5.4 — Fetch remote links (design docs, API specs)

```
Tool: mcp__claude_ai_Atlassian__getJiraIssueRemoteIssueLinks
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
```

Store URLs as `REMOTE_LINKS[]`. If any link points to an OpenAPI/Swagger spec, note it in `API_SPECS[]`.

### 5.5 — Validate required fields

If any of the following are empty after extraction, post a comment and STOP for that ticket:

```
Tool: mcp__claude_ai_Atlassian__addCommentToJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
  comment: "⚠️ **Missing ticket information**\n\nCannot process this ticket. The following are missing:\n- [list missing fields]\n\nPlease fill them in and re-run `/jira-context <TICKET_KEY>`."
```

Required fields: `STORY_ID`, `STORY_TITLE`, `ACCEPTANCE_CRITERIA` (at least one entry).

---

## STEP 5.6 — Assign, Transition, and Label

After all required fields are validated, update the ticket state:

### Transition to In Progress

```
Tool: mcp__claude_ai_Atlassian__getTransitionsForJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
```

Find the transition ID for "In Progress" (or equivalent). Then:

```
Tool: mcp__claude_ai_Atlassian__transitionJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
  transitionId: <id_for_in_progress>
```

### Assign to current user and add label

```
Tool: mcp__claude_ai_Atlassian__editJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
  fields:
    assignee: { accountId: <CURRENT_USER_ACCOUNT_ID> }
    labels: ["claude-assigned"]
```

> Skip this step silently if the ticket is already "In Progress" or already has the `claude-assigned` label.

---

## STEP 6 — Build and Return Context Object

For each ticket, produce a structured context object:

```json
{
  "TICKET_KEY": "CAT-8",
  "TICKET_URL": "https://<org>.atlassian.net/browse/CAT-8",
  "CLOUD_ID": "<cloud-id>",
  "STORY_ID": "US-001",
  "STORY_TITLE": "View prior authorization queue",
  "STORY_PERSONA": "As a care coordinator...",
  "STORY_PRIORITY": "High",
  "ISSUE_TYPE": "Story",
  "TICKET_STATUS": "To Do",
  "LABELS": ["claude-assigned"],
  "ASSIGNEE_ACCOUNT_ID": "<accountId or null>",
  "LINKED_REQUIREMENTS": ["FR-001", "FR-002", "NFR-004"],
  "ACCEPTANCE_CRITERIA": [
    { "id": "AC-001", "text": "Given ... When ... Then ..." }
  ],
  "TEST_CASES": [
    { "id": "TC-001", "text": "..." }
  ],
  "CODE_ARTIFACTS": [
    "frontend/src/components/AuthQueue/AuthQueue.tsx"
  ],
  "REMOTE_LINKS": [],
  "API_SPECS": [],
  "CURRENT_USER_ACCOUNT_ID": "<accountId>"
}
```

For `--all`, return an array of these objects sorted by ticket number ascending.

---

## STEP 7 — Print Summary

Print a human-readable summary for each fetched ticket:

```
════════════════════════════════════════════════════
  Jira Fetch Ticket — Result
════════════════════════════════════════════════════

  Ticket : CAT-8  (https://<org>.atlassian.net/browse/CAT-8)
  Story  : US-001 — View prior authorization queue
  Status : To Do  |  Priority: High  |  Type: Story
  Persona: As a care coordinator...

  Requirements : FR-001, FR-002, NFR-004
  Acceptance Criteria : 3 found (AC-001, AC-002, AC-003)
  Test Cases          : 2 found (TC-001, TC-002)
  Code Artifacts      : 1 path
  Remote Links        : 0

  ✅ Context object ready — pass to /jira-story-executor or other skills.
════════════════════════════════════════════════════
```

If any required field was missing and the ticket was skipped, show it as `⚠️ SKIPPED`.

---

## ERROR HANDLING

### Atlassian MCP not connected
→ Connect via Claude Code settings → MCP servers → `https://mcp.atlassian.com/v1/mcp`.

### MCP auth expired / 401
→ Re-authenticate via Claude Code MCP settings.

### Ticket not found
```
{"errorMessages":["Issue does not exist or you do not have permission to see it."]}
```
→ Verify project key, ticket number, and "Browse Projects" permission.

### No tickets returned by JQL
→ All tickets in this project may already be Done.
  Try: `project = <JIRA_PROJECT_KEY> ORDER BY key DESC` to confirm the project key is correct.

### STORY_ID missing from ticket
→ The ticket description must contain `Story ID: US-XXX` or a label like `US-001`,
  or the summary must start with `[US-001]`.
  Add one of these and re-run.

### ADF parsing returns empty description
→ The ticket description may use a format not yet handled (e.g. pure table ADF nodes).
  Check `fields.description.content` manually and extract the relevant sections by hand.
---

## Next Step

Ticket context loaded. Suggest to the user:

> **Step 2 of 12 →** Run `/brainstorm $TICKET_KEY` to clarify requirements, explore the solution space, and produce `docs/$TICKET_KEY/Plan.md`.
