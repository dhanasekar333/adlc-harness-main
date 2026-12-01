---
name: sdlc-test
description: Test stage. test-writer per applicable tier (from acceptance criteria, not implementation), run_tier.py to execute, evidence copy, traceability build. Triggers on sdlc stage `tests`.
---

# sdlc-test

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- One launch per applicable tier, in one message. `subagent_type: test-writer`.
  Inputs: `KEY`, `TIER: unit|api|e2e`, `STATE: docs/<KEY>/state.json`, `PLAN: docs/<KEY>/plan.md`.
  Expected: writes only test files; returns `{"tier", "files", "tests", "failing_findings"}`.
- Fix launch, for failing tests: `subagent_type: implementer`. Inputs: `KEY`, `TASK: FIX-<tier>`,
  `FAILURE: <failing test names and messages from tests-summary.json>`, `FILES: <files named in the failure>`.


1. Applicable tiers: all configured in `sdlc.config.json` minus `facts.tiers_not_applicable`; skip e2e if no frontend.
2. Launch one `test-writer` per tier in one message (write tests only). Run `capabilities.py` first so absent tooling is known.
3. Execute: `python "${CLAUDE_PLUGIN_ROOT}/scripts/run_tier.py" --key <KEY> --tier unit` (then api, then e2e). Servers for api/e2e must be up
   (worktree env gives ports); if not reachable the tier is `blocked` = fail.
   The API tier needs a backend that is running the CURRENT code. A server started before the implementation (or without reload) answers
   404 for new routes, which looks like a code bug but is not. If the API tier fails on a route that exists in the code, check the running
   server before touching any test; if it is stale, ask the user to restart it (do not kill processes you did not start).
4. Failures go back to `implementer` as findings (never loosen assertions), then re-run the tier.
5. E2E done → `python "${CLAUDE_PLUGIN_ROOT}/scripts/evidence_copy.py" --key <KEY>`; then `python "${CLAUDE_PLUGIN_ROOT}/scripts/build_traceability.py" --key <KEY>`.
6. `gates.py --table` for UNIT/API/E2E/TRACEABILITY. Zero tests in an applicable tier fails. (Figma is its own stage, `figma`, run by skill `figma-ui-check`.)

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage tests`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id tests --status done`, otherwise `--status failed --note "<why>"` and stop.
