---
name: create-tasks
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Convert an approved brainstorm or implementation plan into a structured docs/$TICKET_KEY/tasks.md via /speckit-plan. Invoked by the brainstorm skill or directly. Triggers on \"turn this plan into tasks\", \"break this down into a task list\", \"create the Jira tasks for this feature\"."
---

# create-tasks

Convert a brainstorm or implementation plan into a structured `tasks.md` using `/speckit-plan`.

**Invoked by:** `skills/brainstorm/SKILL.md` (Free Mode Phase 3) or directly by the user.

## ⛔ COMPULSORY — Output & Jira comment rules (cannot be skipped)

1. **`tasks.md` is always produced.** Every run MUST write `docs/$TICKET_KEY/tasks.md`. Never finish without it. This holds in both Jira mode and local (chat) mode.
2. **Clickable URLs only.** Any URL written into a Jira comment MUST be a clickable link — markdown `[label](url)` (renders as an ADF link mark in Jira). Bare plain-text URLs are forbidden.
3. **No colliding issue tokens.** Do not write bare `LETTERS-NUMBER` tokens (e.g. `AC-1`, `AC-2`) in Jira text — Jira auto-links them to other projects' issues. Use `Criterion 1` / `AC #1` in prose; keep `criteria_id` machine IDs inside `tasks.md` only, never in Jira comments.

> **Local (chat) mode — `MODE=local`.** When invoked by `story-executor` (or directly)
> with `MODE=local` and no Jira ticket, rules 2–3 do not apply — there is no Jira comment
> to post. Skip any Jira-comment substep entirely. Rule 1 (write `tasks.md`) still applies;
> `TICKET_KEY` is the local slug, so `docs/$TICKET_KEY/tasks.md` resolves to
> `docs/$SLUG/tasks.md`.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "turn this plan into tasks" | convert the brainstorm/plan into `tasks.md` |
| "create the Jira tasks for this feature" | break the plan down and create tasks |
| "break this down into a task list" | generate a structured `tasks.md` |

---

## Input

Expects one of:
- A brainstorm opportunity statement + exploration output (from Free Mode)
- An approved implementation plan (from Seeded/Ticket Mode) with `TICKET_KEY` set
- Direct call with a plan description in `$ARGUMENTS`

---

## STEP 1 — Invoke speckit-plan

Run `/speckit-plan` with the plan content as context.

Pass the full plan or exploration summary as the input. `/speckit-plan` will break it down into structured, actionable tasks.

---

## STEP 2 — Build tasks.md

From the `/speckit-plan` output, generate a `tasks.md` file with this structure:

```markdown
# Tasks: [TICKET_KEY or feature title]

**Generated:** [date]
**Source:** [Jira ticket TICKET_KEY / brainstorm session]

## Tasks

### Phase 1 — [phase name]

- [ ] **[task title]**
  - Description: [what to do]
  - Files: [files to touch]
  - Acceptance: [how to verify done]

- [ ] **[task title]**
  ...

### Phase 2 — [phase name]

...

## Notes

[any decisions, constraints, or open questions captured during brainstorm]
```

Group tasks by phase (e.g. Setup, Backend, Frontend, Tests, Deploy).
Each task must be specific enough to act on — no vague tasks like "implement feature".

---

## STEP 3 — Save tasks.md

**If `TICKET_KEY` is set** (came from Seeded/Ticket Mode):

```bash
mkdir -p docs/$TICKET_KEY
```

Save to `docs/$TICKET_KEY/tasks.md`.

Tell the user:
> "Tasks saved to `docs/$TICKET_KEY/tasks.md`. Run `/jira-story-executor $TICKET_KEY` to start implementation."

**If no `TICKET_KEY`** (came from Free Mode):

Ask the user: "Where should I save tasks.md? (e.g. `docs/my-feature/tasks.md`)"

Save to the path they specify.

Tell the user:
> "Tasks saved. Use `/jira-story-executor` to start implementation when ready."

---

## STEP 4 — Show summary

Print a summary to the user:

```
════════════════════════════════════════════════════
  create-tasks — Done
════════════════════════════════════════════════════

  Tasks file : docs/$TICKET_KEY/tasks.md
  Total tasks: [N]
  Phases     : [phase 1], [phase 2], ...

  Next: run /jira-story-executor $TICKET_KEY to implement.
════════════════════════════════════════════════════
```

---

## Next Step

`docs/$TICKET_KEY/tasks.md` created. Suggest to the user:

> **Step 4 of 12 →** Run `/implement-code` to generate code for each task using subagent-driven development.
