---
name: sdlc-mockup
description: Mockup stage for UI tickets. Launches mockup-builder to produce docs/<KEY>/mockup.html. Skipped when has_ui is false. Triggers on sdlc stage `mockup`.
---

# sdlc-mockup

Skip when state fact `has_ui` is false (`state.py next` does this automatically).
Launch `mockup-builder`; verify `docs/<KEY>/mockup.html` exists and contains no remote assets
(`grep -E 'src="https?:' mockup.html` must be empty). Mark stage done. Do not edit source files.
