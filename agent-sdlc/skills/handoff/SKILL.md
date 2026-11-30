---
name: handoff
description: Preserve verified target identity, decisions, evidence, blockers, and next steps for another session or agent.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

# Handoff

## Required inputs

The active task, exact repository or project identity, current branch or worktree state, and the intended purpose of the next session.

## Optional inputs

Specs, plans, decision records, issue URLs, commits, test evidence, blockers, and user-supplied focus for the next session.

## Required companion skills

None.

## Output

A redacted Markdown handoff saved under the operating system's temporary directory, with a unique descriptive filename.

## Process

1. Verify the exact repository, current branch, base branch, worktree, task identity, and authoritative artifacts from live state where available.
2. Summarize the goal, constraints, completed work, current state, blockers, remaining steps, and verification evidence.
3. Add a **suggested skills** section for the next session and identify the first concrete action.
4. Do not duplicate specs, plans, Architecture Decision Records, issues, commits, or diffs. Reference their paths, identifiers, or URLs.
5. Redact credentials, private identifiers, personal data, and unrelated context. Preserve evidence boundaries and unverified claims.
6. Read the completed handoff and verify every path, branch, commit, and status before delivering it.

## Completion criterion

A fresh agent can identify the correct target, understand what is done and not done, and continue from the first remaining action without reconstructing the prior conversation.

## Stop conditions

Stop when target identity is unresolved, live state contradicts the conversation, sensitive material cannot be safely summarized, or the requested next-session purpose is unknown.

## Next recommended skill

Recommend the first task-relevant skill inside the handoff; otherwise no fixed successor is required.
