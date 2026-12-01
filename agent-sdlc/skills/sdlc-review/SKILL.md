---
name: sdlc-review
description: Independent code review stage. Runs code-reviewer and spec-reviewer (read-only) in parallel, stores their JSON via record_summary.py, loops fixes with a fresh re-review. Triggers on sdlc stage `review`.
---

# sdlc-review

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- Launch both reviewers in one message, both read-only:
  - `subagent_type: code-reviewer`. Inputs: `KEY`, `STATE: docs/<KEY>/state.json`, `DIFF: docs/<KEY>/.raw/change.diff`,
    `FILES: docs/<KEY>/.raw/change-files.txt`. Expected: JSON `{"verdict", "findings"}`.
  - `subagent_type: spec-reviewer`. Same inputs. Expected: the same JSON shape.
- Fix launch, for blocking findings only: `subagent_type: implementer`. Inputs: `KEY`, `TASK: FIX-<finding id>`,
  `FINDINGS: <the blocking findings as JSON>`, `FILES: <files named in them>`.
- Re-review: run `make_diff.py` again, then launch both reviewers again. Expected: `fresh_review_after_fixes: true` in the stored JSON.


1. Build the change set: `python "${CLAUDE_PLUGIN_ROOT}/scripts/make_diff.py" --key <KEY>` (reviewers have no Bash; they read `docs/<KEY>/.raw/change.diff`). Re-run it before every fresh re-review. (`code-review-report.md` is optional; the gate reads review-summary.json.)
2. Launch `code-reviewer` (quality/safety) and `spec-reviewer` (diff vs acceptance criteria) in one message. They return JSON.
3. For each, `echo '<json>' | python "${CLAUDE_PLUGIN_ROOT}/scripts/record_summary.py" --key <KEY> --kind review` (merge the two findings lists first;
   findings without evidence are dropped; severities normalised).
4. `blocking_open > 0` → launch `implementer` per finding group, then set `fixes_applied`, run a **fresh** review again and
   store with `fresh_review_after_fixes: true`. Max 3 rounds, then ask the user.
5. `gates.py --table`: CODE_REVIEW_PASSED must be pass. UNVERIFIED is never pass.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage review`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id review --status done`, otherwise `--status failed --note "<why>"` and stop.
