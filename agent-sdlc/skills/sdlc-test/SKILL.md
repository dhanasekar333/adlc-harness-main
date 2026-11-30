---
name: sdlc-test
description: Test stage. test-writer per applicable tier (from acceptance criteria, not implementation), run_tier.py to execute, evidence copy, traceability build. Triggers on sdlc stage `tests`.
---

# sdlc-test

1. Applicable tiers: all configured in `sdlc.config.json` minus `facts.tiers_not_applicable`; skip e2e if no frontend.
2. Launch one `test-writer` per tier in one message (write tests only). Run `capabilities.py` first so absent tooling is known.
3. Execute: `python "${CLAUDE_PLUGIN_ROOT}/scripts/run_tier.py" --key <KEY> --tier unit` (then api, then e2e). Servers for api/e2e must be up
   (worktree env gives ports); if not reachable the tier is `blocked` = fail.
4. Failures go back to `implementer` as findings (never loosen assertions), then re-run the tier.
5. E2E done → `python "${CLAUDE_PLUGIN_ROOT}/scripts/evidence_copy.py" --key <KEY>`; then `python "${CLAUDE_PLUGIN_ROOT}/scripts/build_traceability.py" --key <KEY>`.
6. `gates.py --table` for UNIT/API/E2E/TRACEABILITY. Zero tests in an applicable tier fails. (Figma is its own stage, `figma`, run by skill `figma-ui-check`.)

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage tests`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id tests --status done`, otherwise `--status failed --note "<why>"` and stop.
