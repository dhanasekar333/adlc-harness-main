# v2 test log

Fixture repo (outside this repo): `frontend/` (Vite + Vitest + Jest api tier + Playwright), `backend/` (FastAPI + pytest), git on `main`.
Platform: Windows 11, Python 3.14, Node 24, npm 11, Playwright chromium 1255. Run from a Git Bash shell with the fixture venv first on PATH.

## Run A: script-level runs against the fixture (verified)
| Script | Result |
| --- | --- |
| `capabilities.py` | Correct map. No eslint/tsc/prettier/ruff/mypy in fixture, so those report false. |
| `changed_files.py` | Sees unstaged, untracked and (earlier) committed files; docs/ excluded. |
| `run_checks.py` | `na` when nothing changed, `build` pass, tooling-absent checks `skipped`. Seeded AWS-style key gave `secret_findings: 1` and `CHECKS_PASSED fail`. |
| `run_tier.py` unit | Vitest JSON (2) plus pytest JUnit XML (1) merged: 3/3. |
| `run_tier.py` api | Jest JSON against a live uvicorn: 2/2. |
| `run_tier.py` e2e | Playwright JSON: 1/1 (after bug 1). Ran in a worktree against port 3020 from `.sdlc/worktree.env`. |
| `parse_results.py` | Real Vitest, Jest, pytest and Playwright output parsed with no field-name changes needed. |
| `evidence_copy.py` | Copied the real Playwright screenshot; manifest written. |
| `build_traceability.py` | `ALL_VERIFIED`, 6/6 ACs. Matched `[TC-005][AC-005]` (Playwright) and `test_TC_006_AC_006_` (pytest). |
| `gates.py --table`, `pr_body.py` | Correct tables; PR blocked while review/audits pending. |
| `--headed` | Not used anywhere in v2 scripts. Only the old v1 `playwright-tests` skill mentions it. |

## Bugs found and fixed (each has a regression test in `tests/test_integration_fixes.py`)
1. `run_tier.py` marked e2e `blocked` ("frontend not reachable") before Playwright could start its own `webServer`. Fix: skip the reachability pre-check when the Playwright config defines `webServer`.
2. `state.py init --context ctx.json` silently stored the string "ctx.json" as the context; `build_traceability.py` then crashed. Fix: `--context` must be a JSON object or `@file`.
3. Captured tool output contained ANSI colour codes in gate reasons. Fix: `run()` strips them.
4. No script detected an implementer editing files outside its task `Files:`. New `check_scope.py`; wired into `sdlc-implement`.
5. `ticket_graph.py` guessed a dependent ticket's base as `feature/<KEY>` while real branches carry a slug. Fix: tickets may carry `branch`.

## Run F: negative tests (verified against real tool output)
| Case | Result |
| --- | --- |
| Zero tests in a tier | Vitest exits "no test files", tier `blocked`, gate fail |
| Skipped test | gate fail "0 failed, 1 skipped of 3" |
| API server down | tier `blocked`, `API_TESTS_PASSED` fail (never skipped) |
| Seeded secret | `CHECKS_PASSED` fail |
| Reviewer finding without evidence | dropped (`dropped_without_evidence: 1`) |
| Fixes applied, no fresh re-review | `CODE_REVIEW_PASSED` fail |
| AC no task covers | `check_tasks.py` fails, lists uncovered ACs |
| Brief with TODO and remote asset | `validate_brief.py` fails on both |
| Implementer edits outside `Files:` | `check_scope.py` lists the files (after bug 4) |
| `.env` write (Write tool and `echo >>`), `git add .`, `git push --force` | hook scripts exit 2 with message when fed hook JSON. **Not verified inside a live Claude Code session.** |

## Run E: worktrees (partly verified)
Verified: 3 worktrees with distinct ports (3010/3020/3030, 8010/8020/8030) and DB names; waves `[[A-1,A-2],[A-3]]`;
A-3 created from A-1's branch; e2e ran inside a worktree on its own port; `remove --force` cleaned all three.
Not verified: `--continue-on-fail` behaviour (orchestrator prose, needs a live session), `npm ci` with the `--install` flag.

## Not run
- B (chat mode), C (Jira mode), D (multi-ticket via `/sdlc`) as live sessions: they need `/sdlc` running in Claude Code with the plugin installed. No Jira key was available.

## Phase 4 and 5 checks (no live session)
| Check | Result |
| --- | --- |
| `claude plugin validate agent-sdlc` | Passes. Discovers `/sdlc`, 13 `sdlc-*` skills, 13 agents, 3 hooks. Only warning left: no plugin icon. Earlier README_MISSING and `.DS_Store` fixed. |
| `${CLAUDE_PLUGIN_ROOT}` in skill/command markdown | **Documented** as substituted in skill, command and agent bodies (docs agent). Not verified live. Markdown snippets now use `python "${CLAUDE_PLUGIN_ROOT}/scripts/x.py"`. It is not visible to Bash-tool env, so it must appear in the text. |
| Agent frontmatter (`tools`, `disallowedTools`, `model: inherit`, `maxTurns`) | **Documented** as supported. `permissionMode`/`hooks`/`mcpServers` are ignored for plugin agents. Not exercised live. |
| Tool restriction | Docs: a subagent with Bash can still change files. Fixed by design: reviewers/auditors now have only Read, Grep, Glob and read `.raw/change.diff` from `make_diff.py`. Test asserts it. Live "make an auditor write a file" not run. |
| `$ARGUMENTS` | Quoted values are one argument (documented). `--flags` handling not documented. `resolve_mode.py --args-stdin` added so free text with quotes cannot break the shell. Not run live. |
| Concurrent agents in one message | Not documented, not verified. |
| Hooks from PowerShell | `sh` is **not** on plain PowerShell PATH (verified). Hooks pinned with `"shell": "bash"` (Git Bash). Whether the field is honored was not verified live; Windows needs Git for Windows. |
| Windows | Full suite (42 tests) passes from Git Bash and PowerShell. `npx.CMD` / `npm.CMD` resolved via `shutil.which`. UTF-8 output fine. Long worktree paths not stressed. |
| Skill trigger collisions | v1 skill descriptions tagged "[v1 legacy ...]"; `parallel-multi-ticket` marked deprecated. Not checked against a live model. |
| Dry run / resume | `dry_run.py` prints per-ticket stage plan; resume covered by unit test (`running` stage is returned again). A real killed run was not tested. |

## Flow diagram (mandatory) - checks
| Check | Result |
| --- | --- |
| `diagram.py check` on a valid flow | ok, 8 nodes / 8 edges, every node grounded in plan.md |
| Missing fence, `pie` header, single node, ungrounded node | rejected with a reason (unit tests) |
| `diagram.py svg` output | one `data-node` per node; labels HTML-escaped; back edge drawn dashed; arrowheads stop at box edges |
| Render check | SVG rendered in headless Chromium and viewed: boxes, labels, arrows and the dashed loop visible |
| `verify_artifacts --stage plan` | fails when plan-diagram.md is missing or invalid (content check) |
| `verify_artifacts --stage decision` | fails when the brief has no SVG in section id=plan; passes once embedded |
| `validate_brief.py` | fails when the plan section has no SVG |
Not verified: how the SVG looks inside Confluence or in a dark theme.

## v1 cleanup and agent consolidation
- Agents 12 -> 6: `reviewer` (AXIS quality | spec) replaces the two reviewers, `auditor` (AUDIT security | a11y | design | hipaa) replaces the four auditors,
  `task-breaker` and `docs-drafter` became steps in `sdlc-tasks` and `sdlc-docs`. Remaining: planner, implementer, test-writer, mockup-builder, reviewer, auditor.
- Found while doing it: the v2 audit checklists were 6-line summaries while the v1 audit skills had 186-253 lines of checks. The v1 checklists were ported
  into the references before the v1 skills were deleted (tests pin the key rules).
- Found while doing it: `pr-review` launched read-only reviewers but never built the diff file they read. It now runs `make_diff.py` first.
- New hook `guard_state.py`: direct writes to `state.json`, `*-summary.json`, `.raw/` and `evidence/manifest.json` are blocked.
- Removed: both v1 commands and 25 v1 skills (including the 8 that referenced third-party plugins). Tag `v2-before-v1-removal` has them.
- Kept: commit, pr-review, handoff, gcp-deploy, vercel-deploy, pytest-unit-tests, nextjs-template, python-template (scaffolding), figma-ui-check,
  supabase-migrations, confluence.
- Not verified: the carried-over skills in a live run; the shapes of the summary files `confluence` reads.
