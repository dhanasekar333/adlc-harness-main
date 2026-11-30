---
name: parallel-docs
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Use when the SDLC documentation step needs to publish Confluence page + Jira comment + README updates concurrently. Triggered by the documentation step of `jira-story-executor` (replaces sequential STEP 8.5), or by requests like \"publish docs in parallel\", \"Confluence + Jira + README at once\", \"write docs concurrently\". Dispatches one subagent per documentation channel — Confluence page body (HTML), Jira comment (ADF markdown), and README updates (markdown diff) — in a single Agent batch so they execute concurrently. Main thread merges them, verifies clickable links, and posts. Generic across projects; each subagent reads the same upstream artifacts (Plan.md, tasks.md, test reports) so all three channels stay in sync."
---

# Parallel Docs — Concurrent Documentation Publishing

## Purpose

Publish all documentation channels at once instead of one-after-another. Independent write-passes run as parallel subagents in a single Agent batch:

| Channel | Subagent scope | Format |
|---|---|---|
| **Confluence page** | Full evidence page body | HTML / ADF |
| **Jira comment** | Summary comment with PR + Confluence links | ADF markdown |
| **README updates** | New env vars, scripts, dependencies | Markdown diff |

Wall-clock = slowest channel, not the sum. A 4 min Confluence + 2 min Jira + 3 min README runs in ~4 min instead of ~9 min.

## When to invoke

- From `jira-story-executor` STEP 8.5 (replaces sequential confluence pass).
- Directly by the user: `/parallel-docs $TICKET_KEY` or "publish ICSCP-10 docs in parallel".

## Required inputs

- `TICKET_KEY` — e.g. `ICSCP-10`
- `ARTIFACTS` — paths to:
  - `docs/$TICKET_KEY/Plan.md`
  - `docs/$TICKET_KEY/tasks.md`
  - `docs/$TICKET_KEY/parallel-test-summary.json`
  - `docs/$TICKET_KEY/parallel-checks-summary.json` (if run)
  - `docs/$TICKET_KEY/parallel-audits-summary.json` (if run)
  - `docs/$TICKET_KEY/traceability-report.md`
- `PR_URL` — link to the PR (created in STEP 8)
- `CONFLUENCE_SPACE_KEY` — from `.env`
- `JIRA_SPACE_URL` — from `.env`
- `SCREENSHOTS_DIR` — optional path to captured screenshots

If any required artifact missing, stop and tell the user which file is absent. Do not draft docs from incomplete evidence.

---

## Process

### STEP 1 — Pre-flight verification (sync, fast)

Verify all upstream artifacts exist and PR was created:

```bash
for f in $ARTIFACTS; do
  [ -f "$f" ] || { echo "MISSING: $f"; exit 1; }
done

# PR URL must be set
[ -n "$PR_URL" ] || { echo "MISSING: PR_URL — STEP 8 must complete first"; exit 1; }

# Confluence + Jira space config must be loaded
[ -n "$CONFLUENCE_SPACE_KEY" ] && [ -n "$JIRA_SPACE_URL" ] || { echo "MISSING: Atlassian config"; exit 1; }
```

If anything fails, halt. Documentation drafts require complete evidence — partial docs violate the verification gate.

### STEP 2 — Dispatch three subagents in parallel

Issue all three Agent tool calls in **one single message** so they execute concurrently. Each agent reads the same upstream artifacts but produces a different output.

**Agent 1 — Confluence page:**
```
Draft the Confluence evidence page for $TICKET_KEY.

1. Read agent-sdlc/skills/confluence/SKILL.md completely and follow it.
2. Inputs:
   - Plan: $PLAN_PATH
   - Tasks: $TASKS_PATH
   - Test summary: $TEST_SUMMARY
   - Audits summary: $AUDITS_SUMMARY
   - Traceability: $TRACEABILITY
   - Screenshots: $SCREENSHOTS_DIR
3. Page MUST contain: ticket details + link, the Plan, user decisions / Q&A, build/implementation log, tests run + results, AC evidence (per-AC status), clickable PR link, clickable test-report links.
4. Output: HTML/ADF body ready to POST to Confluence via MCP. Save to /tmp/$TICKET_KEY-confluence-body.html.
5. Do NOT post to Confluence — main thread merges and verifies.

Return ONLY: {
  "channel":"confluence",
  "body_path":"/tmp/$TICKET_KEY-confluence-body.html",
  "page_title":"...",
  "word_count":N,
  "contains_clickable_pr_link":true,
  "contains_clickable_test_links":true
}
```

**Agent 2 — Jira comment:**
```
Draft the Jira comment for $TICKET_KEY.

1. Inputs:
   - PR URL: $PR_URL
   - Confluence page URL: (placeholder; main thread fills after page create)
   - Test summary: $TEST_SUMMARY
   - Audits summary: $AUDITS_SUMMARY
2. Comment MUST contain:
   - Clickable PR link (ADF link mark, not bare URL)
   - Clickable Confluence page link (ADF link mark)
   - Brief summary (3-5 sentences) of what shipped, AC coverage %, test results
   - Test counts per tier (unit / API / E2E)
   - Audit status (any P0 surfaced)
3. Output: ADF markdown body ready to POST to Jira via MCP. Save to /tmp/$TICKET_KEY-jira-comment.adf.
4. Do NOT post to Jira — main thread merges.

Return ONLY: {
  "channel":"jira",
  "body_path":"/tmp/$TICKET_KEY-jira-comment.adf",
  "contains_clickable_pr_link":true,
  "contains_clickable_confluence_link":true,
  "summary_chars":N
}
```

**Agent 3 — README updates (only if needed):**
```
Detect and draft README updates for $TICKET_KEY.

1. Diff $CHANGED_FILES against current README.md / README sections.
2. Identify new content that belongs in README:
   - New env vars → Environment Variables section
   - New npm scripts → Available Scripts section
   - New top-level dependency → Prerequisites section
   - New architecture pattern → Project Structure section
3. Draft a unified diff (POSIX `diff -u` format or just the new content blocks).
4. Save to /tmp/$TICKET_KEY-readme-diff.patch.

Return ONLY: {
  "channel":"readme",
  "needs_update":true|false,
  "diff_path":"/tmp/$TICKET_KEY-readme-diff.patch",
  "sections_touched":["Environment Variables","Available Scripts"],
  "additions":N,
  "deletions":N
}
```

If `needs_update=false`, no file is written and the channel is marked SKIPPED.

Each agent reads the same upstream artifacts but produces disjoint output files in `/tmp/`. No cross-agent coordination needed.

### STEP 3 — Merge and verify (main thread)

After all three agents return, the main thread (not a subagent) does:

1. **Verify Confluence body** — open `/tmp/$TICKET_KEY-confluence-body.html`, confirm it has:
   - Clickable PR link (HTML `<a href="...">` not bare URL)
   - Clickable test-report links
   - Per-AC status table
   - Total word count ≥ 200 (a too-short page means the agent skipped sections)
2. **Verify Jira comment** — open `/tmp/$TICKET_KEY-jira-comment.adf`, confirm:
   - Both PR and Confluence links are ADF `link` marks (not plain text)
   - Comment is < 2000 characters (longer comments get truncated by Jira)
   - Test counts per tier present
3. **Verify README diff** — if `needs_update=true`, open the diff and confirm:
   - Diffs apply cleanly to current README (`git apply --check`)
   - No deletions of unrelated sections

If any verification fails, halt and surface the specific failure. Do not post partial docs.

### STEP 4 — Post to channels in order

Channel posting must happen in order because the Jira comment needs the Confluence page URL:

1. **Post Confluence page first** — call MCP `createConfluencePage`. Capture the returned page URL.
2. **Inject Confluence URL into Jira comment ADF** — replace the placeholder with the actual URL.
3. **Post Jira comment** — call MCP `addCommentToJiraIssue` with the updated ADF body.
4. **Apply README diff** — if `needs_update=true`, apply with `git apply` and commit separately.

Order is critical: Jira comment without the Confluence URL violates the clickable-link hygiene rule.

### STEP 5 — Set gate flag

| Flag | Set true when |
|---|---|
| `DOCS_PUBLISHED` | Confluence page exists (HTTP 200 on fetch) AND Jira comment exists with clickable links AND (README skipped OR README diff applied cleanly) |

If any channel fails, set `DOCS_PUBLISHED=false` and surface the failure. STEP 9 (Jira transition to In Review) reads this flag.

---

## Isolation rules (parallel-safe)

The three subagents write to disjoint paths in `/tmp/`. No conflicts:

| Channel | Write path | Final post |
|---|---|---|
| Confluence | `/tmp/$TICKET_KEY-confluence-body.html` | MCP `createConfluencePage` (main thread) |
| Jira | `/tmp/$TICKET_KEY-jira-comment.adf` | MCP `addCommentToJiraIssue` (main thread) |
| README | `/tmp/$TICKET_KEY-readme-diff.patch` | `git apply` (main thread) |

All three subagents run concurrently because they read the same inputs and produce disjoint outputs. The main thread does the cross-channel coordination (Confluence URL → Jira comment).

---

## Failure handling

| Situation | Action |
|---|---|
| Confluence page POST fails (auth, space not found, rate limit) | Re-prompt user; do not post Jira comment without Confluence URL |
| Jira comment POST fails (auth, link validation) | Re-prompt user; comment can be re-attempted without re-creating Confluence page |
| README diff doesn't apply | Surface the conflict; do not force-apply; user resolves manually |
| One subagent returns malformed JSON | Re-prompt once; if still malformed, treat as SKIPPED for that channel |
| Wall clock > 10 min for any channel | Send a no-op interrupt; flag timeout |

---

## Outputs

Per channel: structured JSON return + draft file in `/tmp/`.
Aggregate: the JSON shape below, written to `docs/$TICKET_KEY/parallel-docs-summary.json`:

```json
{
  "ticket": "$TICKET_KEY",
  "wall_clock_seconds": 248,
  "channels": {
    "confluence": {"posted": true, "page_url": "...", "word_count": 1842},
    "jira":       {"posted": true, "comment_id": "...", "contains_clickable_links": true},
    "readme":     {"updated": false, "skipped": true, "reason": "no new content detected"}
  },
  "all_posted": true
}
```

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Posting Jira comment before Confluence page (URL unknown) | Order: Confluence → inject URL → Jira |
| Bare URL in Jira comment (not ADF link mark) | Use ADF `link` mark; bare URLs violate jira-context hygiene |
| Auto-applying README diff without verification | `git apply --check` first; surface conflicts to user |
| Drafting docs from incomplete test/audit reports | Pre-flight verifies all artifacts exist before dispatching |
| Posting the same Confluence page twice | `updateConfluencePage` if title matches existing; never create duplicate |
| Letting the README diff delete unrelated sections | Restrict diff hunks to additions; deletions need explicit user approval |
| Confluence page without AC evidence table | Verification step rejects pages < 200 words or missing per-AC status |

---

## Quick Reference

```
Invoke: from jira-story-executor STEP 8.5 (replaces sequential confluence pass)
        or /parallel-docs $TICKET_KEY

Dispatch (single message, three Agent calls):
  Agent 1 → confluence skill     → /tmp/$TICKET_KEY-confluence-body.html
  Agent 2 → ADF builder          → /tmp/$TICKET_KEY-jira-comment.adf
  Agent 3 → README updater       → /tmp/$TICKET_KEY-readme-diff.patch

Main thread:
  Verify all three drafts
  Post Confluence → capture URL
  Inject URL into Jira ADF
  Post Jira comment
  Apply README diff
  → parallel-docs-summary.json + DOCS_PUBLISHED flag
```