# Naming (single source: `scripts/slug_branch.py`)

- Jira branch: `feature/<KEY>-<slug>`; chat branch: `feature/<slug>`. Never `feat/`.
- Slug: lowercase ASCII, words joined by `-`, max 5 words / 40 chars, stop-words dropped.
- Docs folder: `docs/<KEY>/` (chat mode key = slug).
- IDs: requirements `FR-001`, criteria `AC-001`, test cases `TC-001`, tasks `T-001`, findings `F-001` (3 digits).
- Never call the slug function twice with different logic; always call the script.
