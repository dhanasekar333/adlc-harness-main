# agent-sdlc (v2)

A Claude Code plugin that runs the whole SDLC from one command: story (Jira ticket or a chat description) -> plan -> human approval -> tasks -> code -> checks -> independent review -> tests -> traceability -> audits -> PR -> docs.
`/sdlc` only conducts. Skills do the work, isolated subagents write code, tests and reviews, and Python scripts decide every fact (modes, branch names, test results, gate flags).

## Install
```bash
claude plugin marketplace add <path-or-repo-of-this-folder's-parent>   # root has .claude-plugin/marketplace.json
claude plugin install agent-sdlc@bt-agent-sdlc
# or, for a trial run:  claude --plugin-dir ./agent-sdlc
```
Needs Python 3.9+ (standard library only) and Git. On Windows use Git for Windows (hooks run through its `sh`).

## Configure
Copy `sdlc.config.json` from the plugin to your project root and edit what differs (it is deep-merged over the defaults):
```json
{ "frontend_dir": "web", "backend_dir": "api", "jira": { "project_key": "ICSCP" }, "base_branch": "main" }
```
Tiers (`unit`, `api`, `e2e`) and static checks are defined there too: each has a command, a working directory and the tooling it needs.
Absent tooling is reported as `skipped`, never as passed. Playwright should read `BASE_URL` / `API_BASE_URL` from the environment.
The API tier needs a backend already running the current code (use your dev server's reload mode); a stale server answers 404 for new routes.
Add `docs/*/.raw/` to your `.gitignore` as well: raw tool output is never part of a change set, but this keeps it out of `git status`.

## Run
| You type | What happens |
| --- | --- |
| `/sdlc ICSCP-8` or `/sdlc 8` | One Jira ticket (strict gates) |
| `/sdlc ICSCP-11 ICSCP-12` | Several tickets in dependency order |
| `/sdlc --all --parallel` | Worktree per ticket, own ports and test DB; the main thread launches every wave |
| `/sdlc add a FAQ page with search` | Chat mode: no Jira, lenient gates for absent tooling, branch `feature/<slug>` |
| `/sdlc --dry-run ...` | Prints each stage, its owner, human gate, and what would be skipped and why |
| `/sdlc --resume ICSCP-8` | Continues at the first stage not `done` (state lives in `docs/<KEY>/state.json`) |

You are asked in the main conversation at two points only: clarifying questions and plan approval, then the push / PR confirmation.
Nothing is pushed, posted to Jira/Confluence or opened as a PR without that confirmation.

## Gates
`scripts/gates.py` computes every flag from files on disk (`docs/<KEY>/*-summary.json`); no prompt can declare one passed.
`python scripts/gates.py --key ICSCP-8 --table` shows them. Rules: zero tests in an applicable tier fail; a skipped test fails the tier;
an unreachable server is `blocked` = fail; a review needs a fresh re-review after fixes; findings without evidence are dropped.
Full table: `references/gate-matrix.md`. Vocabulary (P0-P3, APPROVED / NEEDS_FIXES / UNVERIFIED): `references/severity-and-verdicts.md`.

**Waiving a gate** (only with the user's say-so, always shown in the PR body):
```bash
python scripts/state.py waive --key ICSCP-8 --flag E2E_PASSED --reason "staging down, approved by <name>"
```

## Safety hooks
Block writes to `.env*` (not `.env.example`) and key files, shell redirects into `.env`, `git add .` / `-A`, and force pushes. A fourth hook (`guard_state.py`) blocks direct writes to `docs/<KEY>/state.json`, `*-summary.json`, `.raw/` and `evidence/manifest.json`, so gates can only be fed by the pipeline scripts. It covers the Write, Edit and MultiEdit tools and common shell writes; it cannot see code that writes the file from inside another program.
Reviewers and auditors have no Bash/Write/Edit tools; they read `docs/<KEY>/.raw/change.diff` made by `scripts/make_diff.py`.

## Extend
- **New stage:** add an entry to `pipeline/pipeline.json` (`id`, `owner`, `modes`, `produces`, optional `gates`, `skip_if`, `human_gate`), write `skills/sdlc-<name>/SKILL.md` ending with `verify_artifacts.py` + `state.py stage`, and if it sets a gate add it to `scripts/gates.py` and `references/gate-matrix.md`.
- **New agent:** add `agents/<name>.md` with a minimal `tools:` list (read-only agents get Read, Grep, Glob only), a JSON-only return, and a row in `references/agent-contracts.md`.
- **Test it:** `python -m unittest discover -s tests`. A test checks every `script.py --flag` in the docs against the real argparse.

## Legacy
The v1 commands and the v1-only skills were removed. git tag `v2-before-v1-removal` has the last state that contained them; the old design docs are in `docs/archive/`. Replacement notes: `docs/V2_THIRD_PARTY_REPLACEMENTS.md`; test history: `docs/V2_TEST_LOG.md`.

## Flow diagram (mandatory)
The plan stage writes `docs/<KEY>/plan-diagram.md` (a Mermaid flowchart, source of truth). `python scripts/diagram.py --key K check` validates
it: a mermaid block, supported syntax, at least one edge, and every node grounded in plan.md. The decision stage runs
`diagram.py --key K svg` and embeds the SVG in the brief's plan section. Missing diagrams fail `verify_artifacts.py`.
Supported syntax: `flowchart TD|LR`, boxes `[ ]`, rounded `( )`, stadium `([ ])`, decisions `{ }`, edges `-->` with optional `|label|`, `-- label -->`.

## Where everything is
See `ARCHITECTURE.md` for every file, how the agents, skills, scripts and references link together, and how `pipeline/pipeline.json` works.
