# agent-sdlc v2: new files only

Copy this folder's contents over `agent-sdlc/` in the repo (no existing file is overwritten).
Requires Python 3.9+ (stdlib only). Run the tests: `python -m unittest discover -s tests`.

| Folder | What | Count |
| --- | --- | --- |
| `commands/sdlc.md` | thin orchestrator (single, sequential, all, parallel, chat) | 1 |
| `skills/sdlc-*` | 13 stage skills | 13 |
| `agents/` | planner, task-breaker, implementer, test-writer, 4 auditors, docs-drafter, mockup-builder | 10 |
| `scripts/` | deterministic logic: modes, slugs, state, gates, tests, traceability, evidence, secrets, ADF, worktrees | 22 |
| `hooks/` | guard_secrets, guard_commands, format_python, `hooks.v2.json` | 4 |
| `references/` | 14 shared rule docs | 14 |
| `templates/` | plan, tasks, decision brief, ticket, confluence page | 5 |
| `pipeline/pipeline.json`, `sdlc.config.json` | stage table, per-project config | 2 |
| `tests/test_sdlc.py` | 31 unit tests | 1 |

## Changes needed in EXISTING files (not included)
1. `.claude-plugin/plugin.json`: bump version to 2.0.0.
2. `hooks/hooks.json`: replace its content with `hooks/hooks.v2.json` (use `python3` instead of `python` on macOS/Linux).
3. `agents/code-reviewer.md`, `agents/spec-reviewer.md`: make them return the JSON finding format in
   `references/severity-and-verdicts.md` (each finding needs `evidence`) so `record_summary.py` can store it.
4. `CLAUDE.md`: point rules to `references/`, and say `/sdlc` is the entry point.
5. Deprecate (do not delete yet): `jira-story-executor`, `story-executor`, `parallel-multi-ticket`, `pr-review`'s references to
   non-existent `security-auditor`/`test-writer` (they now exist).
6. Reuse existing skills unchanged where v2 calls them: `figma-ui-check`, `supabase-migrations`, `confluence` (MCP calls).
7. Set `jira.project_key` and `jira.atlassian_tool_prefix` in `sdlc.config.json` (or env `JIRA_PROJECT_KEY`).
