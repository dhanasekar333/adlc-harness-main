---
name: sdlc-test
description: Test stage. test-writer per applicable tier (from acceptance criteria, not implementation), run_tier.py to execute, evidence copy, traceability build. Triggers on sdlc stage `tests`.
---

# sdlc-test

1. Applicable tiers: all configured in `sdlc.config.json` minus `facts.tiers_not_applicable`; skip e2e if no frontend.
2. Launch one `test-writer` per tier in one message (write tests only). Run `capabilities.py` first so absent tooling is known.
3. Execute: `python run_tier.py --key <KEY> --tier unit` (then api, then e2e). Servers for api/e2e must be up
   (worktree env gives ports); if not reachable the tier is `blocked` = fail.
4. Failures go back to `implementer` as findings (never loosen assertions), then re-run the tier.
5. E2E done → `python evidence_copy.py --key <KEY>`; then `python build_traceability.py --key <KEY>`.
6. (Figma tickets: run skill `figma-ui-check`; record with `record_summary.py --kind figma`.) `gates.py --table` for UNIT/API/E2E/TRACEABILITY. Zero tests in an applicable tier fails.
