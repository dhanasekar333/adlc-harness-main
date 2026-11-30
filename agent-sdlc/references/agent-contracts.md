# Subagent contracts

Every subagent gets: (1) the ticket key, (2) the path to `docs/<KEY>/state.json`, (3) the exact files it may
read/write, (4) the output file it must produce. It does not inherit session variables, so never rely on them.

| Agent | Writes | Tools | Returns |
| --- | --- | --- | --- |
| planner | plan.md + facts | Read, Grep, Glob, Write(docs only) | JSON facts |
| task-breaker | tasks.md | Read, Write(docs only) | task count, waves |
| implementer | source files for ONE task | Read, Edit, Write, Bash | files changed |
| test-writer | test files | Read, Write, Bash | files, test ids |
| code-reviewer / spec-reviewer | review-summary.json | Read, Grep, Glob (no Bash; read `.raw/change.diff` from `make_diff.py`) | verdict |
| security/a11y/design/hipaa auditors | report + entry | Read, Grep, Glob (no Bash; read `.raw/change.diff` from `make_diff.py`) | verdict, counts |
| docs-drafter | confluence-draft.md | Read, Write(docs only) | file path |
| mockup-builder | mockup html | Read, Write | file path |

Orchestrator after every agent: run `verify_artifacts.py`, then `state.py stage`, then `gates.py`.
Read-only is enforced by the `tools:` list, not by asking nicely.
