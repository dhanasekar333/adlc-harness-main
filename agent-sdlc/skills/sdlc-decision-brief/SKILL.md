---
name: sdlc-decision-brief
description: Builds plan-decision-brief.html from the template, validates it, and runs the human approval gate (APPROVED / REJECTED / SUGGESTIONS). Triggers on sdlc stage `decision`.
---

# sdlc-decision-brief

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/diagram.py" --key <KEY> svg` (writes `docs/<KEY>/plan-diagram.svg` from the Mermaid source). Fill `${CLAUDE_PLUGIN_ROOT}/templates/decision-brief.html` from plan.md, the SVG and the mockup. Put the SVG file's content, unchanged, inside `<section id="plan">` in place of the template's placeholder sentence; every claim row has
   a `data-status` (confirmed, tested, proposed, inference, assumption, unknown). Save to `docs/<KEY>/plan-decision-brief.html`.
2. `python "${CLAUDE_PLUGIN_ROOT}/scripts/validate_brief.py" --file docs/<KEY>/plan-decision-brief.html --acs <AC list>`. Fix and repeat until ok.
3. Show the brief to the user (open the file) and ask: **APPROVED**, **REJECTED**, or **SUGGESTIONS: ...**.
   - SUGGESTIONS: update plan.md and the brief, re-validate, ask again.
   - REJECTED: stop; record with `state.py set decisions`.
4. Only after APPROVED: `state.py approve --key <KEY> --gate plan-approval --note "APPROVED"`, then `state.py stage --key <KEY> --id decision --status done`. This is a human gate; never self-approve. Parallel mode runs this in Phase A.

**Finish (always):** `python "${CLAUDE_PLUGIN_ROOT}/scripts/verify_artifacts.py" --key <KEY> --stage decision`; if ok, `python "${CLAUDE_PLUGIN_ROOT}/scripts/state.py" stage --key <KEY> --id decision --status done`, otherwise `--status failed --note "<why>"` and stop.
