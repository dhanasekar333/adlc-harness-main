---
name: sdlc-plan
description: Plan stage. Runs the planner agent in two passes (questions, then plan.md), records scope facts, and generates the flow diagram automatically from the plan. Triggers on sdlc stage `plan`.
---

# sdlc-plan

## Launch contract
Every launch uses the Agent tool with the `subagent_type` shown. The prompt must include the inputs listed, as plain `NAME: value` lines. Agents cannot read this skill, so pass paths, not summaries.
- Pass 1: `subagent_type: planner`. Inputs: `PASS: 1`, `KEY: <KEY>`, `STATE: docs/<KEY>/state.json`, `DOCS: docs/<KEY>`.
  Expected return: JSON `{"questions": [...]}` with at most 5 questions.
- Pass 2: only after `state.py approve --gate clarifying-questions` is recorded (after the user's answers, or right after pass 1 when it returned no questions).
  `subagent_type: planner`. Inputs: `PASS: 2`, `KEY`, `STATE`, `DOCS`, `ANSWERS: <the user's answers, verbatim>`.
  Expected: writes `docs/<KEY>/plan.md`; returns JSON `{"facts": {...}, "plan": "docs/<KEY>/plan.md"}`.


1. Launch the `planner` agent, pass 1. If it returns questions, ask the user (this runs in the main thread, so you can).
   In unattended parallel mode (Phase B) questions were already resolved in Phase A.
2. Record the clarifying-questions gate, then launch pass 2:
   - Questions were asked: after the user answers, `state.py approve --key <KEY> --gate clarifying-questions --note "answers received"`.
   - Pass 1 returned no questions: there is no human answer to wait for. Record it yourself with `--note "no questions asked"` and do not ask the user to confirm anything.
   Then launch `planner`, pass 2, with the answers (if any). It writes `docs/<KEY>/plan.md` and returns facts.
3. Store facts: `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" fact --key <KEY> --name has_ui --value true` (repeat per fact; tiers_not_applicable as JSON).
4. **Flow diagram (mandatory).** Write `docs/<KEY>/plan-diagram.md`: one ```mermaid `flowchart TD` block (LR for wide flows)
   whose nodes are the steps in plan.md, using the words of plan.md in the labels. Mermaid subset: `A[box]`, `B(round)`,
   `C([stadium])`, `D{decision}`, edges `-->`, `-->|label|`. Then `python "${CLAUDE_PLUGIN_ROOT}/scripts/diagram.py" --key <KEY> check`
   must print `ok: true`. Fix and repeat; the stage does not finish without it.
5. `verify_artifacts.py --stage plan`; `state.py stage --key <KEY> --id plan --status done`.

Never edit source files in this stage.
