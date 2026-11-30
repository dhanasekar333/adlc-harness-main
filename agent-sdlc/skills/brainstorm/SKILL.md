---
name: brainstorm
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] MANDATORY before any implementation planning. Explores ticket/feature intent, asks clarifying questions, writes docs/$TICKET_KEY/Plan.md, cuts the feature branch, then hands off to create-tasks. Triggers on \"come up with an implementation plan\", \"create an implementation plan\", \"plan this ticket/story\", \"what's the plan for X\", \"how should we implement X\", \"fetch and implement\", or any request to plan before coding."
---

# /brainstorm — Brainstorm Function

## ⚠️ MANDATORY TRIGGER — READ BEFORE ANYTHING ELSE

**This skill MUST be invoked before any implementation planning — regardless of how the user phrases the request.**

Trigger phrases that REQUIRE invoking this skill first (non-exhaustive):

| User says… | Required action |
|------------|----------------|
| "come up with a detailed implementation plan" | Invoke `agent-sdlc:brainstorm` |
| "create an implementation plan" | Invoke `agent-sdlc:brainstorm` |
| "plan this ticket / story" | Invoke `agent-sdlc:brainstorm` |
| "what's the plan for X" | Invoke `agent-sdlc:brainstorm` |
| "how should we implement X" | Invoke `agent-sdlc:brainstorm` |
| "think through how to build X" | Invoke `agent-sdlc:brainstorm` |
| "fetch PCAT-N and come up with a plan" | Invoke `agent-sdlc:jira-context` then `agent-sdlc:brainstorm` |
| "fetch and implement" (any Jira ticket) | Invoke `agent-sdlc:jira-context` then `agent-sdlc:brainstorm` BEFORE implement-code |

**Why this matters:**
- Inline planning in chat is lost after the session ends.
- `docs/$TICKET_KEY/Plan.md` is the only persistent record of decisions.
- Clarifying questions derived from brainstorming the ticket MUST be answered before coding starts — not skipped because the plan "seems obvious".
- The feature branch is created here, not ad-hoc later.

**NEVER do this:**
- Present an implementation plan as inline markdown and proceed to code.
- Skip brainstorm because the ticket ACs "seem straightforward".
- Let the user ask "why was Plan.md not created" after the fact.

**The rule is simple: plan in chat → wrong. Plan via brainstorm skill → correct.**

## ⛔ COMPULSORY — Required artifacts (cannot be skipped)

Every brainstorm that runs to approval MUST leave these on disk under `docs/$TICKET_KEY/`:

- **`Plan.md`** — the implementation plan (this skill writes it on approval).
- **`tasks.md`** — the structured task breakdown. After saving `Plan.md`, you MUST hand off to the `create-tasks` skill so `docs/$TICKET_KEY/tasks.md` is generated. The story is not "planned" until BOTH files exist.

Use the canonical location `docs/$TICKET_KEY/` for both files — do not scatter them elsewhere.

---

You are running the **Brainstorm** function.

Three modes depending on how you were invoked:

- **Seeded mode** — called from `/jira-story-executor` with pre-loaded ticket context. Skip framing. Go straight to codebase exploration, implementation planning, and diagrams.
- **Ticket mode** — user called directly with a ticket reference (e.g. `/brainstorm ticket 8`, `/brainstorm CAT-8`). Fetch the ticket first, then run seeded mode.
- **Free mode** — called standalone with no context and no ticket reference. Help the engineer think through an idea.

## Mode Detection

Check in this order:

1. `STORY_TITLE` and `TICKET_KEY` already set → **Seeded mode**
2. `$ARGUMENTS` contains a ticket reference (number, key, or "ticket N") → **Ticket mode**
3. Neither → **Free mode**

---

## EXISTING PLAN CHECK (Seeded and Ticket mode only)

Before asking any questions, check if a saved plan already exists for this ticket:

```bash
ls docs/$TICKET_KEY/Plan.md 2>/dev/null
```

**If `docs/$TICKET_KEY/Plan.md` exists:**

Show the user:

> "I found an existing plan for **$TICKET_KEY**. Here it is:"

Display the full contents of `docs/$TICKET_KEY/Plan.md`.

Then ask:

> "Do you want to proceed with this plan, or make changes?"

- **Proceed** → skip clarifying questions and codebase exploration, go straight to Step 5 (Return to caller) with the existing plan
- **Make changes** → ask clarifying questions (what to change), update the plan in memory, save updated `Plan.md`, then return

**If no plan exists:** continue to clarifying questions as normal.

---

## PLAN APPROVAL AND SAVE

After generating the plan and diagrams (Step 4 of Seeded Mode), present the plan to the user and ask:

> "Here is the implementation plan for **$TICKET_KEY — $STORY_TITLE**. Does this look right, or would you like to adjust anything before I save it?"

- **Approved** → save to disk (see below) and return to caller
- **Adjust** → take feedback, revise the plan, ask again — repeat until approved

**On approval, add label and create feature branch (Seeded and Ticket mode only):**

```yaml
Tool: mcp__claude_ai_Atlassian__editJiraIssue
Args:
  cloudId: <CLOUD_ID>
  issueIdOrKey: <TICKET_KEY>
  update:
    labels: [{"add": "claude-plan-ready"}]
```

```bash
BRANCH="feat/$TICKET_KEY"
git checkout -b "$BRANCH" 2>/dev/null || git checkout "$BRANCH"
echo "Branch: $BRANCH"
```

> Skip branch creation if already on `feat/$TICKET_KEY`. Skip label if already present.

**On approval, save the plan:**

```bash
mkdir -p docs/$TICKET_KEY
```

Write `docs/$TICKET_KEY/Plan.md` with this structure:

```markdown
# Plan: $TICKET_KEY — $STORY_TITLE

**Generated:** [date]
**Persona:** $STORY_PERSONA
**Priority:** $STORY_PRIORITY

## Clarifications

$USER_DECISIONS

## Implementation Plan
[full plan from Step 3]

## Architecture Diagrams
[diagrams from Step 4, as mermaid blocks]

## Files to Create / Modify
[file table]

## Testing Plan
[unit + E2E plan]

## Estimated Complexity
[Low / Medium / High]
```

Tell the user:

> "Plan saved to `docs/$TICKET_KEY/Plan.md`. In future sessions, run `/brainstorm $TICKET_KEY` to resume from this plan."

---

## SEEDED MODE (invoked from /jira-story-executor)

Used when `/brainstorm` is called with Jira ticket context already loaded:
`STORY_TITLE`, `TICKET_KEY`, `STORY_PERSONA`, `ACCEPTANCE_CRITERIA[]`.

### Step 1 — Brainstorm the ticket, then ask clarifying questions (MANDATORY — cannot be skipped)

Before any codebase exploration or planning, **internally brainstorm the ticket** to surface
questions that genuinely need answers. Do not ask generic questions — only ask what you
actually cannot determine from the ticket, the ACs, and the codebase.

**Phase A — Internal analysis (silent, no output to user)**

Read the ticket's title, description, and every AC carefully. Then think through:

- What is the user's goal and what does "done" actually look like?
- Which parts of the codebase will need to change, and are there multiple valid approaches?
- Are there edge cases in the ACs that could be interpreted more than one way?
- Are there dependencies on other tickets, components, or third-party services?
- Is there anything in scope that could be unexpectedly large or risky?
- Are there things NOT stated in the ticket that a developer would need to decide?

From this analysis, generate a list of questions. A question belongs on the list only if:
- It cannot be answered from the ticket description or ACs alone
- Getting it wrong would lead to rework or a plan that misses the intent
- It is specific to THIS ticket — not a generic question you would ask on any ticket

**If (and only if) you are 200% certain the ticket leaves zero ambiguity** — every decision
is fully constrained by the ACs, there are no viable alternative approaches, and no
implementation detail is left to interpretation — you MAY skip to Step 2.
This exception should be rare. When in doubt, ask.

**Phase B — Ask your derived questions (ONE at a time)**

Show the ticket summary first:

> "I have the context for **$TICKET_KEY — $STORY_TITLE**. I've thought through the ticket
> and have [N] questions before I start planning — I'll ask them one at a time."

Ask each question individually. Wait for the answer before asking the next.
The questions come entirely from your Phase A analysis — they will differ per ticket.

Examples of the kind of questions that arise from real analysis (do NOT hardcode these):
- "The AC says 'notify the user' — should this be an in-app toast, an email, or both?"
- "There are two existing components that could handle this — should I extend `ComponentA` or build a new one?"
- "This touches the billing flow. Should I treat this as a breaking change and create a migration?"
- "AC-3 says 'admin only' — does that mean the UI element is hidden, or disabled with a tooltip?"

**After all questions are answered**, store them as `USER_DECISIONS`:

```markdown
### 🙋 User Decisions — Clarifying Questions

| # | Question | User's Answer |
|---|----------|---------------|
| 1 | [question derived from analysis] | [answer verbatim] |
| 2 | [question derived from analysis] | [answer verbatim] |
| … | … | … |

> These answers were collected before implementation began and directly shaped the plan.
```

Keep `USER_DECISIONS` in session — pass it to the confluence skill when returning.

### Step 2 — Explore the codebase

Read the relevant command file for the story type (see CLAUDE.md Plugin Reference table).

Explore:

- Files to create or modify
- Existing patterns, conventions, architecture
- Database/schema, API, and UI touchpoints
- Similar existing features for consistency

### Step 2.5 — UX/UI shape pass (UI tickets only)

**If the ticket touches any user-visible UI** (pages, components, forms, wizards, dashboards):

Invoke the **`impeccable`** skill with the sub-command `shape` before writing the implementation plan:

```
/impeccable shape <feature description from ticket>
```

`shape` produces a UX brief: screen inventory, interaction model, states (empty/loading/error), layout direction, and component candidates. This brief feeds directly into Step 3's "UI/component changes" section and into `ui-mockup` if a visual preview is needed.

**Skip this step** if the ticket touches backend/DB only (no rendered surface changes).

---

### Step 3 — Create the implementation plan

Using answers from Step 1, codebase exploration, and the `shape` output (if UI), prepare a detailed plan covering:

- One-line feature summary
- Every file to create or modify (with reason)
- Step-by-step implementation approach
- Database/schema changes (if any)
- API endpoints to add/modify (if any)
- UI/component changes (if any) — informed by `shape` output
- Testing plan (unit + E2E)
- Estimated complexity: Low / Medium / High

### Step 4 — Generate diagrams using plan-diagram skill

Read `skills/plan-diagram/SKILL.md` completely.
Follow every instruction to generate Mermaid diagrams.
Append diagrams to the plan output BEFORE returning control.
Skip any diagram the skill says to skip — do not invent nodes.

### Step 5 — Return to caller

Return the full plan + diagrams to the caller, along with `USER_DECISIONS`.
The caller (jira-story-executor) must forward `USER_DECISIONS` to the confluence skill.
Do not route to `/speckit-plan`.

---

## TICKET MODE (user called with ticket reference)

Used when the user calls `/brainstorm ticket 8`, `/brainstorm CAT-8`, `/brainstorm 8`, etc. directly — no prior context loaded.

### Step 1 — Fetch ticket details

Read `skills/jira-context/SKILL.md` completely and run it with the ticket reference from `$ARGUMENTS`.

Pass the ticket key/number as the argument. `jira-context` will:
- Resolve the ticket key (e.g. `8` → `CAT-8`)
- Verify Atlassian MCP is connected
- Fetch full ticket detail from Jira
- Return a structured context object

### Step 2 — Load context from fetch result

From the returned context object, set:

- `TICKET_KEY` — e.g. `CAT-8`
- `STORY_TITLE` — ticket summary
- `STORY_PERSONA` — parsed persona from description
- `ACCEPTANCE_CRITERIA[]` — AC entries from ticket
- `LINKED_REQUIREMENTS[]` — FR/NFR/BR IDs
- `TEST_CASES[]` — TC entries

### Step 3 — Brainstorm the ticket, then ask clarifying questions (MANDATORY)

Context is loaded. Before planning, run the full **Step 1 of Seeded Mode** (Phase A internal
analysis → Phase B derived questions). The questions come from your analysis of THIS ticket —
not a fixed list. Collect and store answers as `USER_DECISIONS` (same format).

### Step 4 — Run Seeded Mode

Context and answers are ready. Proceed to **Step 2 of SEEDED MODE** (codebase exploration).

---

## FREE MODE (standalone use)

Used when called directly by an engineer without pre-loaded context.

Your job: help the engineer think through an idea BEFORE any commitment to build. No specs, no code, no tasks. Just structured thinking that leads to clarity.

### Phase 1 — Framing

Before any exploration starts, set the context so the thinking stays grounded in the project's domain.

Ask the user:

1. "What's on your mind? Problem, idea, or 'what if' — don't worry how to frame it."

Reflect their answer back in 2–3 sentences. Confirm it's right.

Then say: "Let's explore this properly. I'm handing you to a deep-dive exploration session now."

### Phase 2 — Deep exploration via superpowers:brainstorming

Invoke `superpowers:brainstorming` now.

Before invoking, prime it with this context so it stays relevant:

> "The user is exploring [summarize their idea in one sentence]. They are approaching this from an engineering perspective. Keep the exploration grounded in: the project's domain workflows, technical feasibility, and the goal of producing a buildable feature. When exploration completes, return control to /brainstorm for routing."

Let `superpowers:brainstorming` run fully. Do not interrupt it.

### Phase 3 — Routing (after superpowers:brainstorming completes)

When `superpowers:brainstorming` finishes, resume here.

Synthesize what was explored into a one-paragraph opportunity statement. Show it to the user.

Then ask: "What do you want to do next?"

Offer two paths:

1. Keep exploring — loop back to Phase 2 with a new angle
2. Turn this into tasks — invoke `skills/create-tasks/SKILL.md` with the exploration summary

Route based on their answer:

- More exploration → invoke `superpowers:brainstorming` again with updated context
- Turn into tasks → read `skills/create-tasks/SKILL.md` and run it with the opportunity statement and exploration output as context

---

## Rules (Free Mode only)

- No code. No architecture. No task lists. This is thinking only.
- One question at a time. Never ask multiple questions in the same message.
- If the user is stuck, offer examples or analogies — don't leave them hanging.
- If the user already knows what they want, skip to Phase 3 immediately.
- End every session with the opportunity statement written down — even if rough.

---

## Project context

When probing, connect ideas back to the project's domain where relevant:

- Domain workflows, operational efficiency, user experience
- Greenfield apps — no existing code constraints
- Target users: engineers

---

*Brainstorm ready. Detecting mode — seeded, ticket, or free...*

---

## Next Step

Brainstorm complete and `docs/$TICKET_KEY/Plan.md` saved. Suggest to the user:

> **Step 3 of 12 →** Run `/create-tasks` to convert the plan into a structured `docs/$TICKET_KEY/tasks.md` ready for implementation.
