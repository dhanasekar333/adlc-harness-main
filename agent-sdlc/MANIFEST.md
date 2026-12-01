# agent-sdlc v2 manifest

Historical note: v2 was merged over the v1 plugin, and the old v1 pipeline was later removed (git tag `v2-before-cleanup` has the last
state that contained it). The current structure, and how every file links to the others, is in `ARCHITECTURE.md`. How to install and
run it is in `README.md`.

Counts today: 6 agents, 13 stage skills (`skills/sdlc-*`) plus the reused v1 skills `figma-ui-check`, `supabase-migrations` and
`confluence`, 1 command (`/sdlc`), the scripts in `scripts/`, the hooks in `hooks/`, references in `references/`, templates in
`templates/`, `pipeline/pipeline.json` and `sdlc.config.json`.
