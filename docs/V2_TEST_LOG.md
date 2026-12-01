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

## Live run (headless, chat mode, no Jira)
Setup: Claude Code 2.1.333 on Windows 11, `claude -p ... --plugin-dir agent-sdlc --resume <session>` for each turn; no MCP servers
(`--strict-mcp-config`), no user-level settings, `gh`, `git push`, `git remote`, `rm`, `curl` and `wget` disallowed, spend capped per turn.
Project: a small Vite + FastAPI app with one test per tier. Request: `/sdlc add a FAQ page with a search box to the frontend. The backend
should serve the FAQ list at GET /faq.` The human gates were played by the tester in later turns (disclosed): confirm the criteria, then type APPROVED.

### Result
All stages through `pr_gate` ran and the gate table was recomputed from disk with `gates.py`: PR READY (checks skipped for absent lint, typecheck
and format tools, which chat mode allows). Unit 12/12, API 5/5, e2e 4/4, traceability ALL_VERIFIED (AC-001..AC-004), audits CLEAR (3 audits).
Not run on purpose: the ship stage. 22 agent launches: planner 2, mockup-builder 1, implementer 7, reviewer 6, test-writer 3, auditor 3.
Cost: run 1 (aborted) $0.27, run 2 (full) $4.21, hook test $0.06 (turns of run 2: 0.04, 0.36, 1.67, 2.15).

### Verified live
| Claim | Evidence |
| --- | --- |
| `/sdlc` and the skills load; `${CLAUDE_PLUGIN_ROOT}` expands in command and skill markdown | the model ran scripts by their real plugin paths |
| Free text goes through `resolve_mode.py --args-stdin` safely | turn 1 |
| A skill launches an agent by following its launch contract (agent name and inputs) | `agent-sdlc:planner` and 21 other launches |
| Agents are launched in one message where the skill says so | 2 reviewers, 3 test-writers, 3 auditors, 2 fix implementers |
| Human gates wait for the human; the model never approved for itself | `plan-approval` recorded only after the APPROVED turn |
| The review fix loop works | 3 review rounds, 3 fix launches, fresh re-reviews, final APPROVED, `fresh_review_after_fixes: true` |
| Reviewers find real defects | an early-typing bug, mockup mismatches and a missing response model were caught and fixed |
| A failing tier stops the run and the model does not loosen tests or kill unknown processes | stale backend: API 2/5, model stopped and asked |
| Evidence screenshots are linked per AC and traceability is derived from them | 4 screenshots, AC-002..AC-004 |
| Hooks fire in a real session on Windows (`sh run.sh`, `"shell": "bash"`) | Write to state.json, Write of .env, `echo >` into a summary file, `git add .`: all four blocked, state files byte-identical afterwards |
| Docs-only stages did not touch source | `git status` showed only docs/ untracked after plan, mockup and decision |

### Defects found by the live run (fixed, with regression tests in `tests/test_live_findings.py` and `tests/test_live_run2.py`)
1. The context stage finished with an empty acceptance-criteria list (the model ran `state.py init` before the user confirmed and never set the context).
   Now `state.py stage --status done` and `verify_artifacts.py` both refuse without a title and numbered criteria, and the skill writes
   `docs/<KEY>/context.json` after confirmation and passes it to `init`.
2. The clarifying-questions gate cost a human turn even when the planner had no questions. It now records itself with "no questions asked".
3. The conductor marks a stage running before invoking it, but the context stage creates the state file. The bootstrap order is now documented.
4. `docs/<KEY>/.raw/` (raw tool output, change.diff) would be committed by the ship stage in a project without a matching .gitignore. It is now excluded from every change set.

### Observations (documented or open)
- The API tier needs a backend running the current code. A stale server answers 404 for new routes and looks like a code bug. Documented in `sdlc-test`
  and the README. The pipeline cannot start the backend itself; a `server_cmd` option (like Playwright's `webServer`) is a possible later change.
- One generated API test ("stable across calls") passed on two identical 404 bodies. A rule against assertions that cannot fail was added to
  `references/test-conventions.md`; the reviewer did not catch it.
- Cost is real: about $4 for a small feature, most of it in the review rounds and the audits.
- The model made one shell-quoting mistake with a heredoc and recovered.

### Not verified (still)
Jira mode (ticket fetch, ADF comment, Confluence docs stage), the ship stage (commit, push, PR), parallel `/sdlc --all --parallel` with worktrees,
`--resume` after a killed run, `--dry-run` through `/sdlc`, whether agents truly ran concurrently (they were launched together), and how the mockup
looks in a browser.
