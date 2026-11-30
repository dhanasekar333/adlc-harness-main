---
name: sdlc-plan
description: Plan stage. Runs the planner agent in two passes (questions, then plan.md), records scope facts, and generates the flow diagram automatically from the plan. Triggers on sdlc stage `plan`.
---

# sdlc-plan

1. Launch the `planner` agent, pass 1. If it returns questions, ask the user (this runs in the main thread, so you can).
   In unattended parallel mode (Phase B) questions were already resolved in Phase A.
2. Launch `planner`, pass 2, with the answers. It writes `docs/<KEY>/plan.md` and returns facts.
3. Store facts: `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" fact --key <KEY> --name has_ui --value true` (repeat per fact; tiers_not_applicable as JSON).
4. Generate the flow diagram from plan.md yourself (no user call): a Mermaid or inline-SVG flowchart of the plan's steps,
   saved as `docs/<KEY>/plan-diagram.md`. Use the standard project colours only.
5. `verify_artifacts.py --stage plan`; `state.py stage --key <KEY> --id plan --status done`.

Never edit source files in this stage.
