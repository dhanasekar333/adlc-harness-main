---
name: pr-review
description: >
  Comprehensive pull request review workflow. Use when the user asks to review a PR,
  before merging a feature branch, or after completing implementation work.
  Delegates to specialized agents for code review, security, and test coverage.
disable-model-invocation: true
user-invocable: true
---

You are running a thorough PR review. Execute each phase and report findings.

## Phase 1 — Context

```bash
# See what this PR changes
git log main..HEAD --oneline
git diff main...HEAD --stat
```

Summarize in one sentence: what does this PR accomplish?

## Phase 2 — Code Quality Review

The reviewers have no Bash tool, so first write the change set: `python "${CLAUDE_PLUGIN_ROOT}/scripts/make_diff.py" --key pr-review`
(creates `docs/pr-review/.raw/change.diff` and `change-files.txt`).

Launch the `reviewer` agent twice in one message (read-only, each returns JSON `{verdict, findings[]}`; every finding has `evidence`):
- `subagent_type: reviewer`, inputs `AXIS: quality`, `KEY: pr-review`, `STATE: none`, `DIFF: docs/pr-review/.raw/change.diff`, `FILES: docs/pr-review/.raw/change-files.txt`.
- `subagent_type: reviewer`, same inputs with `AXIS: spec` only when the PR has acceptance criteria to check against (otherwise skip).
Present the findings to the user grouped by severity (P0-P3, see `references/severity-and-verdicts.md`).
This is an ad-hoc review: it does not write `docs/<KEY>/review-summary.json` and does not set any gate.

## Phase 3 — Security Check

Launch the `auditor` agent with `AUDIT: security` (`subagent_type: auditor`, same `KEY`, `DIFF` and `FILES` inputs as above; read-only, returns JSON `{audit, verdict, findings[]}`) on:

- Any route/controller/handler changes
- Authentication or authorization changes
- Database query changes
- Any user input handling

## Phase 4 — Test Coverage

Check test coverage for the PR:

```bash
# Find test files related to changed code
git diff main...HEAD --name-only | grep -v test | head -20
```

For each changed file, verify:

- [ ] At least one test covers the happy path
- [ ] Error/edge cases have tests
- [ ] No tests were deleted without replacement

If coverage is insufficient, list the gaps in the report. Do not launch `test-writer` from here: it writes files from acceptance
criteria inside `/sdlc`. Offer to run `/sdlc --resume <KEY>` or ask the user how to proceed.

## Phase 5 — Checklist

```bash
## PR Review Checklist

### Functionality
- [ ] The change does what the PR description says
- [ ] No unintended side effects on existing functionality
- [ ] Edge cases handled (null, empty, error states)

### Code Quality
- [ ] No dead code introduced
- [ ] No debug logs left in
- [ ] No hardcoded values that should be config/env vars
- [ ] Complex logic has explanatory comments

### Security
- [ ] No secrets or credentials in code
- [ ] User input validated before use
- [ ] Auth checks present on new endpoints

### Tests
- [ ] New functionality has tests
- [ ] Bug fixes have regression tests
- [ ] Tests are meaningful (not just hitting coverage)

### Documentation
- [ ] README updated if needed
- [ ] API changes documented
- [ ] Breaking changes clearly noted

### Verdict: APPROVE / REQUEST CHANGES / NEEDS DISCUSSION
```

Provide specific file:line references for every issue found.
