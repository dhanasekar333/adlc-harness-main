# agent-sdlc v2: how the files fit together

This is the map of every v2 file: what it is, who calls it, and what it reads and writes. It was built by checking
the actual references between files, not from memory. Paths are relative to `agent-sdlc/`.

## 1. The picture in one minute

```mermaid
flowchart TD
  U([You type /sdlc ...]) --> C[commands/sdlc.md conductor]
  C --> P[pipeline/pipeline.json stage list]
  P --> C
  C --> S[skills/sdlc-* one skill per stage]
  S --> A[agents/* isolated workers]
  S --> X[scripts/* facts and checks]
  A --> D[docs KEY files]
  X --> D
  D --> G[scripts/gates.py gate flags]
  G --> C
  R[references rules] --> A
  R --> S
  T[templates shapes] --> A
  H[hooks/ guards] --> A
```

- **Conductor** (`commands/sdlc.md`): reads your input, walks the stage list, asks you at human gates. It holds no domain logic.
- **Stage list** (`pipeline/pipeline.json`): the ordered stages, what each produces, and when it is skipped.
- **Stage skills** (`skills/sdlc-*`): one per stage. Each says what to launch, what to run, and how to finish.
- **Agents** (`agents/*`): isolated workers. Each gets a fresh context and only the tools it needs.
- **Scripts** (`scripts/*`): decide every fact (modes, branch names, test results, gate flags). Python standard library only.
- **References** (`references/*`): the rules. Agents and skills point to them instead of repeating them.
- **Templates** (`templates/*`): the shape of files agents write (plan, tasks, brief, Confluence page).
- **Memory between stages:** `docs/<KEY>/state.json`. Subagents receive file paths, never variables.

Three rules hold everywhere:
1. Skills do work, agents do isolated tasks, scripts decide facts.
2. Only `scripts/gates.py` sets a gate flag. No prompt can declare a gate passed.
3. Reviewers and auditors are read-only through their `tools:` list. They return JSON; `record_summary.py` stores it.

## 2. `pipeline/pipeline.json`, field by field

The file is a list of stages in order. Each stage is one step of the SDLC.

```json
{ "id": "plan", "phase": "A", "owner": "skill:sdlc-plan", "modes": ["jira", "chat"],
  "produces": ["{docs}/{key}/plan.md", "{docs}/{key}/plan-diagram.md"],
  "human_gate": "clarifying-questions" }
```

| Field | Meaning | Who enforces it |
|---|---|---|
| `id` | Stage name. Used as the key in `state.json` `stages` and in `state.py stage --id`. | `state.py` |
| `phase` | A = plan with you, B = build and test (unattended), C = ship. | Informational (printed by `dry_run.py`) |
| `owner` | What does the work: `skill:<name>`, `script:<name>`, or `orchestrator`. | Informational. The conductor reads it to know what to call. |
| `modes` | Which modes run this stage: `jira`, `chat`. A stage not listed for the mode is skipped. | **Enforced** by `state.py next` |
| `requires` | Stages that must be done first. Only stages that apply to the run count (mode and `skip_if`). | **Enforced** by `state.py`: `next` returns the missing stage first, and `stage --status done` is refused. |
| `produces` | Files that must exist and be non-empty when the stage ends. `{docs}` = docs folder, `{key}` = ticket key or slug. | **Enforced** by `verify_artifacts.py`. The plan and decision stages also get content checks. |
| `skip_if` | `no_ui`, `no_schema` or `no_figma`. The stage is skipped only when the matching fact is recorded `false`. | **Enforced** by `state.py next` |
| `human_gate` | The point where the conductor must ask you: `clarifying-questions`, `plan-approval`, `APPLY` (migrations), `pr-gate`. | **Enforced** at `stage --status done`: the answer must be recorded with `state.py approve --gate <name> --note ...`. The record shows a human said yes; the tool cannot verify it. |
| `gates` | The gate flags this stage must satisfy before it can be marked done. | **Enforced** at `stage --status done`. `state.py` asks `gates.py` to compute the flags from the summary files; a flag that is not pass, na, or an accepted skip or waiver refuses the stage. |
| `write_scope` | `docs` on the stages that should only write docs (context, plan, mockup, decision, tasks, docs). | **Enforced** at `stage --status done`. `running` stores a hash of every changed file outside `docs/`. `done` refuses if any of them changed or any new one appeared. |
| `pr_required_flags` (top level) | Flags every PR needs. | **Enforced** by `gates.py` |

The stages in order:

| # | id | Phase | Owner | Modes | Produces | Human gate |
|---|---|---|---|---|---|---|
| 1 | context | A | skill:sdlc-context | jira, chat | state.json | |
| 2 | plan | A | skill:sdlc-plan | jira, chat | plan.md, plan-diagram.md | clarifying-questions |
| 3 | mockup | A | skill:sdlc-mockup | jira, chat | mockup.html (skipped if no UI) | |
| 4 | decision | A | skill:sdlc-decision-brief | jira, chat | plan-decision-brief.html | plan-approval |
| 5 | branch | A | orchestrator | jira, chat | (branch created) | |
| 6 | tasks | A | skill:sdlc-tasks | jira, chat | tasks.md | |
| 7 | implement | B | skill:sdlc-implement | jira, chat | implementation-report.md | |
| 8 | migrate | B | skill:supabase-migrations (v1 skill) | jira, chat | (skipped if no schema) | APPLY |
| 9 | checks | B | skill:sdlc-checks | jira, chat | checks-summary.json | |
| 10 | review | B | skill:sdlc-review | jira, chat | review-summary.json | |
| 11 | tests | B | skill:sdlc-test | jira, chat | tests-summary.json | |
| 12 | figma | B | skill:figma-ui-check (v1 skill) | jira, chat | figma-summary.json (skipped if no Figma) | |
| 13 | traceability | B | script:build_traceability | jira, chat | traceability-summary.json, traceability-report.md | |
| 14 | audits | B | skill:sdlc-audit | jira, chat | audits-summary.json | |
| 15 | pr_gate | C | script:gates | jira, chat | (flags written to state.json) | pr-gate |
| 16 | ship | C | skill:sdlc-ship | jira, chat | pr-body.md | |
| 17 | docs | C | skill:sdlc-docs | jira only | docs-summary.json | |

How `state.py next` walks the list: it returns the first stage whose status is not `done` or `skipped` and whose
mode matches. A conditional stage (`skip_if`) whose fact is `false` is marked `skipped` automatically and passed over.
Because a killed run leaves a stage `running`, `--resume` returns that stage again.

## 3. Link map: which skill uses what

| Skill (stage) | Launches agents | Runs scripts | Reads references and templates |
|---|---|---|---|
| sdlc-context | none | resolve_mode, slug_branch, state, verify_artifacts | references/ticket-format.md |
| sdlc-plan | planner | diagram (check), state, verify_artifacts | templates/plan.md (via planner) |
| sdlc-mockup | mockup-builder | state, verify_artifacts | templates/ (none directly) |
| sdlc-decision-brief | none | diagram (svg), validate_brief, state, verify_artifacts | templates/decision-brief.html |
| sdlc-tasks | none (the skill writes tasks.md itself) | check_tasks, state, verify_artifacts | templates/tasks.md, frontend-structure.md, backend-structure.md |
| sdlc-implement | implementer (one per task) | check_scope, check_tasks, state, verify_artifacts | templates/tasks.md |
| sdlc-checks | implementer (fixes only) | run_checks (includes check_structure), gates, state, verify_artifacts | frontend-structure.md, backend-structure.md (via implementer) |
| sdlc-review | reviewer (AXIS quality and AXIS spec), implementer (fixes) | make_diff, record_summary, gates, state, verify_artifacts | references/severity-and-verdicts.md (via reviewer) |
| sdlc-test | test-writer per tier, implementer (fixes) | capabilities, run_tier, evidence_copy, build_traceability, gates | references/test-conventions.md (via test-writer) |
| sdlc-audit | auditor (AUDIT security, a11y, design, hipaa) | make_diff, record_summary, gates, state, verify_artifacts | references/*-checklist.md (via auditor) |
| sdlc-ship | none (you confirm each step) | gates, changed_files, pr_body, adf, jira_lint, state, verify_artifacts | none |
| sdlc-docs | none (the skill drafts confluence-draft.md itself) | record_summary, adf, jira_lint, state, verify_artifacts | templates/confluence-page.md |
| sdlc-multi-ticket | none (launches per-ticket waves) | ticket_graph, worktree_setup | references/parallel-waves.md |
| commands/sdlc.md | none | resolve_mode, dry_run, slug_branch, state, gates, ticket_graph, verify_artifacts | references/mode-matrix.md (cited) |

## 4. Agents (`agents/`, 6 files)

Each agent is a markdown file with frontmatter (`name`, `description`, `tools`, `disallowedTools`, `model`, `maxTurns`).
The description is what the model reads to decide when to use it.

| Agent | Launched by | Tools | Reads | Writes or returns | Uses |
|---|---|---|---|---|---|
| planner | sdlc-plan (twice: questions, then plan) | Read, Grep, Glob, Write | state.json context, code | pass 1: questions JSON. Pass 2: `plan.md` and facts JSON | templates/plan.md |
| implementer | sdlc-implement, and sdlc-checks / sdlc-review / sdlc-test for fixes | Read, Grep, Glob, Edit, Write, Bash | one task, plan.md, the files in `Files:` | source code for that task, JSON status | CLAUDE.md; check_scope checks its edits |
| test-writer | sdlc-test (one per tier) | Read, Grep, Glob, Edit, Write, Bash | state.json criteria, plan.md (not the code, for behaviour) | test files, JSON test list | references/test-conventions.md |
| mockup-builder | sdlc-mockup | Read, Grep, Glob, Write | plan.md, design tokens | `mockup.html` | none |
| reviewer | sdlc-review (twice: AXIS quality, AXIS spec), pr-review | Read, Grep, Glob (no Bash, no Write) | `.raw/change.diff`; the spec axis also reads state.json acceptance criteria and the bound HTML | JSON verdict and findings | references/severity-and-verdicts.md and the structure references (quality axis); record_summary stores it |
| auditor | sdlc-audit, once per type (security always; a11y and design if has_ui; hipaa if has_phi), pr-review | Read, Grep, Glob | `.raw/change.diff`; design also reads the mockup | JSON findings and a report | the checklist for its AUDIT input: security-checklist.md, a11y-checklist.md, design-checklist.md, hipaa-checklist.md |

Notes:
- Reviewers and auditors have no Bash, so they cannot run `git`. `make_diff.py` writes the change set for them.
- The implementer's fix work for checks, review and tests reuses the same agent with the failing output as input.
- Agents never launch agents. The main thread launches every wave.

## 5. Stage skills (`skills/sdlc-*`, 13 files)

Each skill ends with the same footer: `verify_artifacts.py --stage <id>`, then `state.py stage --status done` (or
`failed` with a note). A stage is never marked done without its files on disk.

| Skill | What it does, in order |
|---|---|
| sdlc-context | Builds the ticket context (Jira via MCP, or chat text). Numbers ACs as AC-001.. and TCs as TC-001.. Computes the branch name, then creates `state.json`. Never invents criteria. |
| sdlc-plan | Runs the planner twice (questions, then plan). Records facts (has_ui, has_schema, has_phi, has_figma, tiers not applicable). Writes `plan-diagram.md` and checks it with `diagram.py check`. |
| sdlc-mockup | Skipped when has_ui is false. Runs mockup-builder. Rejects a mockup with remote assets. |
| sdlc-decision-brief | Renders the plan diagram to SVG, fills the brief template, validates it, then asks you APPROVED / REJECTED / SUGGESTIONS. Only you can approve. |
| sdlc-tasks | Writes tasks.md itself from the template (no agent), validates it with check_tasks, then creates the task list. Tasks are created only after approval. |
| sdlc-implement | Runs one implementer per task, in dependency waves. Only `[P]` tasks with no shared files run together. check_scope flags edits outside `Files:`. |
| sdlc-checks | Runs static checks and the secret scan (run_checks). Failures go to an implementer. A missing tool is reported as skipped, never as passed. |
| sdlc-review | Builds the change set (make_diff). Launches reviewer twice in one message (AXIS quality and AXIS spec). Stores JSON with record_summary. Fixes go to an implementer, then a fresh review. Up to 3 rounds. |
| sdlc-test | Runs test-writer per applicable tier, then run_tier (unit, api, e2e). Copies screenshots (evidence_copy), builds the traceability matrix, then gates. Zero tests or a skipped test fails. |
| sdlc-audit | Launches auditor once per type: security always, a11y and design when has_ui, hipaa when has_phi. Stores each result and writes its report. |
| sdlc-ship | Checks the PR gates. You confirm. Stages files by name (never `git add -A`), commits, pushes, writes the PR body (pr_body). In Jira mode it builds and lints the Jira comment. |
| sdlc-docs | Jira mode only. Drafts the documentation itself (no agent), then the v1 `confluence` skill publishes it. Records the URL. |
| sdlc-multi-ticket | For several tickets: ticket_graph gives the waves and base branches; worktree_setup gives each ticket its own ports and test DB. The main thread runs each wave. |

Carried over from v1 and used by stages: `figma-ui-check` (stage figma), `supabase-migrations` (stage migrate) and `confluence` (used by sdlc-docs).
Mentions of the removed v1 commands in them were replaced with `/sdlc` equivalents and the v1 artifact file names were renamed to the v2 names,
but the shapes of the summary files `confluence` reads were not checked: that needs a live run.

Utility skills kept from v1, outside the pipeline: `commit`, `pr-review`, `handoff`, `gcp-deploy`, `vercel-deploy`, `pytest-unit-tests`,
and the scaffolding skills `nextjs-template` and `python-template` (their rules live in `references/frontend-structure.md` and `backend-structure.md`).

## 6. Scripts (`scripts/`, 27 files)

Scripts print JSON, so the conductor can read them. Exit codes are 0 for ok and 1 for failure, unless noted.

**Routing and state**

| Script | Does | Called by |
|---|---|---|
| resolve_mode.py | Turns `/sdlc` arguments into mode (jira or chat), execution (single, sequential, parallel), ticket keys and flags. Reads stdin with `--args-stdin`. | sdlc.md, sdlc-context |
| slug_branch.py | The one definition of slug and branch name (`feature/ICSCP-8-faq-page`, or `feature/faq-page-search` in chat). | sdlc.md, sdlc-context |
| state.py | Only writer of `state.json`. Subcommands: init, set, fact, stage, flag, waive, next, show, get, approve. `next` applies `skip_if`, `modes` and `requires`. `stage --status done` runs the enforcement checks (requires, write scope, human gate, gate flags) and refuses with reasons. `init` rejects a non-object context. | nearly every skill |
| dry_run.py | Prints each stage per ticket: owner, human gate, run / skip / conditional and why. Changes nothing. | sdlc.md (`--dry-run`) |
| verify_artifacts.py | Checks a stage's `produces` files exist and are non-empty. For plan, also runs the diagram check. For decision, requires an SVG in the brief. | every stage skill |

**Facts about the code**

| Script | Does | Called by |
|---|---|---|
| capabilities.py | Detects which tools the project has (eslint, tsc, prettier, build, vitest or jest, playwright, pytest, ruff, mypy). | sdlc-test, run_checks, run_tier |
| changed_files.py | Lists files changed in committed, staged, unstaged and untracked states. Ignores `docs/`. | run_checks, sdlc-ship, make_diff |
| make_diff.py | Writes `docs/KEY/.raw/change.diff` and `change-files.txt`, so read-only reviewers can read the change. Includes untracked files. | sdlc-review, sdlc-audit |
| check_scope.py | Finds files changed outside the `Files:` lists in tasks.md. | sdlc-implement |
| secret_scan.py | Pattern scan over changed files, with masked excerpts. Library, used by run_checks. | run_checks |

**Running checks and tests**

| Script | Does | Called by |
|---|---|---|
| run_checks.py | Runs lint, typecheck, format, build (each only if the tool exists) and the secret scan. Writes `checks-summary.json`. | sdlc-checks |
| run_tier.py | Runs one tier (unit, api, e2e) from `sdlc.config.json`. Waits for the server only when the tier needs one and Playwright doesn't start its own. Writes `tests-summary.json`. | sdlc-test |
| parse_results.py | Turns Vitest or Jest JSON, Playwright JSON and pytest JUnit XML into one shape. Library, used by run_tier. | run_tier |
| evidence_copy.py | Copies screenshots from the Playwright report into `docs/KEY/evidence/` with a manifest linking each file to its TC and AC. | sdlc-test |
| check_structure.py | Mechanical code-structure rules on changed files: no auth logic in layouts, no hardcoded route strings, no console.log, no ../../ imports, no raw SQL, no os.environ outside config, no DB work in routers, no HTTP in services, no ORM in route models, type hints on signatures. Runs inside run_checks as the `structure` check. | run_checks |
| build_traceability.py | Builds AC to test matrix from test names. An AC is `NO_EVIDENCE` if an e2e test passed but no screenshot is linked. Writes `traceability-summary.json` and the markdown report. | sdlc-test, gates |

**Deciding and recording**

| Script | Does | Called by |
|---|---|---|
| gates.py | Computes every gate flag from the summary files and writes them to `state.json` (unless `--no-write`). Prints the table with signals. The PR is blocked unless every `pr_required_flags` entry passes or is waived. | sdlc-checks, sdlc-review, sdlc-test, sdlc-audit, sdlc-ship, pr_gate |
| record_summary.py | Validates JSON from read-only agents and stores it. Drops findings without `evidence`. Counts blocking issues itself. Kinds: review, audit, figma, docs. | sdlc-review, sdlc-audit, sdlc-docs, skills |
| check_tasks.py | Validates tasks.md: IDs, dependencies, no cycles, every task has Files, Covers and Acceptance, and every AC is covered. Gives parallel waves. | sdlc-tasks, sdlc-implement, verify_artifacts |
| validate_brief.py | Checks the decision brief: title, viewport, sections, no remote assets, no TODO, valid claim statuses, every AC mentioned, and an SVG in the plan section. | sdlc-decision-brief |
| diagram.py | `check` validates `plan-diagram.md` (Mermaid subset, at least one edge, every node grounded in plan.md). `svg` renders it to `plan-diagram.svg`. | sdlc-plan, sdlc-decision-brief, verify_artifacts |
| pr_body.py | Writes the PR description from state, ACs and gates. Includes any waivers. | sdlc-ship |
| adf.py, jira_lint.py | Builds Jira ADF from simple text and lints it (for example, the link to the PR must be a real link). | sdlc-ship, sdlc-docs |

**Parallel tickets**

| Script | Does | Called by |
|---|---|---|
| ticket_graph.py | Turns dependencies into waves, batches by max concurrency, and picks each dependent ticket's base branch. | sdlc-multi-ticket, sdlc.md |
| worktree_setup.py | Creates, removes or lists git worktrees. Each gets unique ports and a test DB name in `.sdlc/worktree.env`. | sdlc-multi-ticket |

Shared code: `sdlc_common.py` (config loading, paths, safe command runner that strips colour codes, JSON helpers,
status signals, UTF-8 output for Windows). Almost every script imports it.

## 7. Hooks (`hooks/`, 6 files)

| File | Type | Does |
|---|---|---|
| hooks.json | Config | Wires the hooks below to events. Every command runs through `run.sh` with `"shell": "bash"`. |
| run.sh | Launcher | Finds a working Python 3 (`python3`, `python`, `py`) and runs the named hook. Needed so the same config works on Windows and macOS or Linux. |
| guard_secrets.py | PreToolUse on Write, Edit, MultiEdit | Blocks writes to sensitive files by name: `.env*` (except `.example`), `.pem`, `.key`, `.p12`, `credentials.json`, similar. Exit 2 blocks. It does not read file contents. |
| guard_state.py | PreToolUse on Write, Edit, MultiEdit and Bash | Blocks direct writes to `docs/<KEY>/state.json`, `*-summary.json`, `.raw/` and `evidence/manifest.json`, by the file tools and by shell redirects, `tee`, `sed -i`, `cp` and `mv`. Gates trust these files, so only the pipeline scripts may write them. Does not see a program that writes the file from inside itself. |
| guard_commands.py | PreToolUse on Bash | Blocks writing into `.env` (including `echo >> .env`), `git add .` and `git add -A`, and force pushes. |
| format_python.py | PostToolUse on Write, Edit | Formats edited `.py` files with ruff if installed. Never blocks. |

Secrets typed into normal code are not caught by the hook. `secret_scan.py` catches them in the checks stage.

## 8. References (`references/`, 16 files)

Rules that agents and skills point to. Each file is a rulebook; nothing parses them, so they are read by the model.

| File | Used by | What it sets |
|---|---|---|
| gate-matrix.md | gates.py, README | What each gate flag needs to pass |
| severity-and-verdicts.md | reviewers, auditors, gate-matrix, README | P0 to P3, APPROVED / NEEDS_FIXES / UNVERIFIED, CLEAR / NEEDS REVIEW / BLOCKED, status signals |
| agent-contracts.md | README, CLAUDE.md | Which agent writes what, its tools and its return |
| state-schema.md | state.py | The shape of `state.json` |
| mode-matrix.md | resolve_mode.py, CLAUDE.md | How each input maps to a mode and execution shape |
| parallel-waves.md | sdlc-multi-ticket | Phases A, B, C for parallel tickets, base-branch rules |
| test-conventions.md | test-writer | Test names with TC and AC ids, tier layout, screenshot rules |
| ticket-format.md | sdlc-context | What a ticket must contain before work starts |
| security-checklist.md | auditor (AUDIT security) | What the security audit looks for |
| a11y-checklist.md | auditor (AUDIT a11y) | WCAG 2.2 AA checks for UI |
| design-checklist.md | auditor (AUDIT design) | Design-system checks, and the diagram palette |
| hipaa-checklist.md | auditor (AUDIT hipaa) | PHI handling checks |
| jira-adf.md | sdlc-ship, sdlc-docs | Posting to Jira safely (ADF, links, no bare ticket keys) |
| naming-conventions.md | sdlc-context (and slug_branch.py) | Slug and branch naming |
| frontend-structure.md | implementer (before frontend code), reviewer (placement judgement), planner, sdlc-tasks | Component placement, the 4 extraction layers, layout stack, middleware-only auth, route constants, Next.js conventions. Copied verbatim from the v1 skills. |
| backend-structure.md | implementer (before backend code), reviewer, planner, sdlc-tasks | Python / FastAPI layout (libs and services), routes module files, service vs repository vs router, typing and import rules. Copied verbatim from the v1 python-template. |

## 9. Templates (`templates/`, 5 files)

| File | Filled in by | Used for |
|---|---|---|
| plan.md | planner | `docs/KEY/plan.md`. Every AC appears in a coverage table with its tier. |
| tasks.md | sdlc-tasks (written by the skill) | `docs/KEY/tasks.md`. The format check_tasks.py reads: `- [ ] T-001 [P] (depends: ...)`, then Files, Covers, Acceptance. |
| decision-brief.html | sdlc-decision-brief | The approval brief. Sections: decision, problem, plan (holds the SVG), tradeoffs, evidence, risks, next. Every claim row has a `data-status`. |
| confluence-page.md | sdlc-docs (written by the skill) | The documentation draft (Jira mode). |
| ticket-template.md | sdlc-context | The shape a complete ticket should have |

## 10. Config, command, manifest, tests, docs

| File | What it is |
|---|---|
| commands/sdlc.md | The only entry point. Its argument hint lists the forms: a ticket, several tickets, `--all --parallel`, free text, `--dry-run`, `--resume`, `--continue-on-fail`. |
| sdlc.config.json | Project settings, deep-merged over the defaults. Directories, ports, Jira project key, `gates` (block_on_p1, strict_modes), worktree settings, test `tiers` and `checks` commands. |
| pipeline/pipeline.json | The stage list (section 2). |
| CLAUDE.md (repo root) | Short project rules. Names `/sdlc` as the entry point and lists only the rules the hooks enforce. |
| README.md | Install, configure, run, gates, waivers, how to extend. |
| MANIFEST.md | Historical note from the v2 merge. |
| .claude-plugin/plugin.json | Plugin manifest, version 2.0.0. |
| tests/test_sdlc.py | Unit tests for the scripts (v2 original, 31 tests, one updated for the diagram rule). |
| tests/test_integration_fixes.py | Regression tests for bugs found in the fixture runs, plus diagram, signals and scope tests. |
| tests/test_docs_cli.py | Checks that every script command in the markdown uses real flags. |

Repo root `docs/`:
- `V2_TEST_LOG.md`: what was run, what broke, what was fixed, and what is still not verified.
- `V2_THIRD_PARTY_REPLACEMENTS.md`: v1 external plugins and their v2 replacements.

## 11. What a run leaves on disk

For a ticket or slug `KEY`, everything lives in `docs/KEY/`:

| File | Written by |
|---|---|
| state.json | state.py (init, set, fact, stage, waive). gates.py adds the flags. |
| plan.md | planner |
| plan-diagram.md | the main thread (sdlc-plan), checked by diagram.py |
| plan-diagram.svg | diagram.py svg |
| mockup.html | mockup-builder |
| plan-decision-brief.html | sdlc-decision-brief, checked by validate_brief.py |
| tasks.md | the main thread via sdlc-tasks, checked by check_tasks.py |
| implementation-report.md | sdlc-implement |
| checks-summary.json | run_checks.py |
| review-summary.json | record_summary.py (review) |
| tests-summary.json | run_tier.py. Raw results in `.raw/`. |
| evidence/ | evidence_copy.py (screenshots and manifest.json) |
| traceability-summary.json, traceability-report.md | build_traceability.py |
| audits-summary.json, `<name>-report.md` | record_summary.py (audit), sdlc-audit |
| pr-body.md | pr_body.py |
| docs-summary.json, confluence-draft.md | record_summary.py (docs), the main thread via sdlc-docs |
| `.raw/change.diff`, `.raw/change-files.txt` | make_diff.py |

Tests in the fixture also left `.raw/` and `evidence/`. They are not part of the plugin.

## 12. Gaps and what was done

Fixed (enforced by code, with tests in `tests/test_enforcement.py`):

1. **`requires`**: `state.py next` returns the missing stage first; `stage --status done` is refused while a required stage is not done.
2. **Human gates**: `stage --status done` is refused until `state.py approve --gate <name>` records the answer.
3. **Gates and write scope**: `stage --status done` is refused while the stage's gate flags are unmet, and while a docs-only stage has changed files outside `docs/`. The write check detects writes by hash; it does not prevent them.
4. **Orphan files**: `references/jira-adf.md`, `references/naming-conventions.md` and `templates/ticket-template.md` are now linked from the skills that use them. A test fails if any reference or template becomes unlinked.

Open:

5. **Carried-over skills not yet verified** (`figma-ui-check`, `supabase-migrations`, `confluence`). Their v1 command mentions are gone, but they were written for the old flow (for example `confluence` reads summary files in v1 shapes and expects Plan.md-style artifacts). Needs a real run to find out what breaks.
6. **Diagram quality** is checked for structure and grounding, not for whether the logic is right.
7. **Writes are detected, not prevented, for docs-only agents.** The hook cannot tell which agent is writing, so a stage refuses to close instead.

## 13. A chat run, file by file

`/sdlc add a FAQ page with search`:

1. sdlc.md runs `resolve_mode.py` (mode chat, slug `faq-page-search`).
2. sdlc-context builds the criteria. `slug_branch.py` gives the branch. `state.py init` creates `state.json`.
3. sdlc-plan: planner asks questions, you answer, planner writes `plan.md` and facts. The main thread writes `plan-diagram.md`. `diagram.py check` must pass.
4. sdlc-mockup (has_ui): mockup-builder writes `mockup.html`.
5. sdlc-decision-brief: `diagram.py svg` makes the SVG, the brief is filled and checked by `validate_brief.py`. You approve.
6. Branch created. sdlc-tasks writes `tasks.md` itself, `check_tasks.py` checks it.
7. sdlc-implement: one implementer per task. `check_scope.py` after each wave.
8. sdlc-checks: `run_checks.py`. sdlc-review: `make_diff.py`, then the two reviewers, stored by `record_summary.py`.
9. sdlc-test: test-writer per tier, `run_tier.py` for unit, api and e2e, `evidence_copy.py`, `build_traceability.py`.
10. sdlc-audit: auditors, stored by `record_summary.py`.
11. pr_gate: `gates.py` shows the table. You confirm the push.
12. sdlc-ship: commit by name, push, `pr_body.py`. `docs` is skipped in chat mode.
