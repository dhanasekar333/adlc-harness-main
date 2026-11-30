---
name: vercel-deploy
description: Use when asked to deploy to Vercel, ship a preview/production deployment, link a Vercel project, pull/set Vercel env vars, check a deployment's status or build logs, roll back, or configure a domain. Connects via the Vercel MCP server (Claude-provided) for inspect/verify and uses the Vercel CLI for the actual deploy. Triggers on "deploy to vercel", "vercel preview", "ship to production", "vercel build logs", "link vercel project", "vercel rollback".
disable-model-invocation: true
---

# /vercel-deploy — Vercel Deployment (MCP-connected, CLI-driven)

Deploy a frontend (or any Vercel-supported) project to Vercel. Like `gcp-deploy`,
this is **stack-agnostic** — Vercel auto-detects the framework (Next.js, Vite,
Astro, SvelteKit, plain static, etc.). Two tools, two jobs:

- **Connect & verify → Vercel MCP server** (`https://mcp.vercel.com`, Claude-provided).
  Authenticate, find the team/project, inspect deployments, read build logs, and
  confirm the live URL after deploying.
- **Build & deploy → Vercel CLI.** Every deploy runs through `vercel` / `vercel --prod`
  so the build, env wiring, and output are reproducible and scriptable.

> Production deploys are gated behind explicit user confirmation — same philosophy
> as the Supabase remote-push gate and the PR-creation gate.

---

## Step 0 — Load config from .env

```bash
[ -f .env ] && export $(grep -E '^VERCEL_(ORG_ID|PROJECT_ID|TOKEN|SCOPE)=' .env | xargs)
echo "VERCEL_PROJECT_ID = ${VERCEL_PROJECT_ID:-❌ NOT SET}"
echo "VERCEL_ORG_ID     = ${VERCEL_ORG_ID:-❌ NOT SET}"
echo "VERCEL_SCOPE      = ${VERCEL_SCOPE:-(personal account)}"
```

| Variable | Purpose |
|----------|---------|
| `VERCEL_PROJECT_ID` | Links the local dir to the right Vercel project (also written to `.vercel/project.json` by `vercel link`). |
| `VERCEL_ORG_ID` | The team/owner the project belongs to. |
| `VERCEL_TOKEN` | Optional — lets the CLI deploy non-interactively (CI). From Account → Settings → Tokens. |
| `VERCEL_SCOPE` | Optional — team slug to pass as `--scope` when deploying under a team. |

If deploying to a remote/CI context and `VERCEL_TOKEN` is missing, either run
`vercel login` interactively or add the token. Never print or commit the token.

---

## Step 1 — Preflight: CLI + MCP

### Vercel CLI

```bash
vercel --version || echo "MISSING"
```

If missing, use `npx vercel <cmd>` (no global install needed), or `npm i -g vercel`.

### Vercel MCP server (Claude-provided)

If the MCP tools aren't loaded yet, start OAuth and STOP for the user:

```yaml
Tool: mcp__plugin_vercel_vercel__authenticate
```

Share the returned authorization URL. After the user authorizes, the real tools
load (`list_teams`, `list_projects`, `get_project`, `list_deployments`,
`get_deployment`, `get_deployment_build_logs`, `deploy_to_vercel`, …). If a
`localhost/callback?...` URL comes back, pass it to
`mcp__plugin_vercel_vercel__complete_authentication`.

If the user can't connect the MCP, you can still deploy via the CLI — just skip
the MCP inspect/verify steps and say so.

---

## Step 2 — Connect & confirm the project (MCP)

```yaml
Tool: list_teams           # if the project lives under a team
Tool: list_projects        # find the project matching VERCEL_PROJECT_ID / repo name
Tool: get_project          # confirm framework preset, root dir, prod domain
```

Confirm with the user which **project** and which **team/scope** before any
production deploy. Note the project's framework preset and root directory — for
this repo the app lives in `frontend/`.

---

## Step 3 — Link the local project

```bash
# Writes .vercel/project.json linking this dir to the Vercel project.
vercel link --yes \
  ${VERCEL_SCOPE:+--scope "$VERCEL_SCOPE"} \
  --project "<project-name>"
# Run from the project root the framework lives in (this repo: frontend/).
```

`.vercel/` is git-ignored by Vercel's tooling — do not commit it.

---

## Step 4 — Sync environment variables

Vercel builds use env vars stored on Vercel, not your local `.env`. Two directions:

**Pull** existing Vercel env vars locally (for local dev / to inspect):

```bash
vercel env pull .env.vercel.local \
  ${VERCEL_SCOPE:+--scope "$VERCEL_SCOPE"}
```

**Add** a variable to a target environment (`development` | `preview` | `production`):

```bash
# Prompts for the value; do NOT pass secrets on the command line.
vercel env add NEXT_PUBLIC_SUPABASE_URL production
```

For a Next.js frontend, browser-exposed vars must be prefixed `NEXT_PUBLIC_`.
Set server-only secrets (e.g. `SUPABASE_SERVICE_ROLE_KEY`) WITHOUT that prefix and
only in the environments that need them. Never echo secret values into logs.

---

## Step 5 — Pre-deploy tests

Run the project's tests before deploying (detect, don't assume):

- `package.json` has a `test` script → `npm test` (from the app dir, e.g. `frontend/`)
- A `tsc`/typecheck script or strict TS → `npx tsc --noEmit`
- Otherwise → ask the user or confirm there are no tests yet

If tests exist and fail, STOP — do not deploy. If there are genuinely none, warn
and get explicit confirmation before shipping untested code.

---

## Step 6 — Deploy (CLI) — production is GATED

Run from the app's root dir (this repo: `frontend/`). Use the helper for safety:

```bash
# Preview (safe, default) — every deploy gets a unique preview URL:
bash agent-sdlc/skills/vercel-deploy/scripts/deploy.sh preview

# Production (gated) — requires APPLY=1:
APPLY=1 bash agent-sdlc/skills/vercel-deploy/scripts/deploy.sh prod
```

Or directly:

```bash
vercel        ${VERCEL_SCOPE:+--scope "$VERCEL_SCOPE"}   # → preview deployment
vercel --prod ${VERCEL_SCOPE:+--scope "$VERCEL_SCOPE"}   # → production (GATED)
```

**⛔ Production deploy gate (MANDATORY):** Before `vercel --prod`, show the user
the project, the target production domain, and the git ref being shipped, then ask
for explicit confirmation. Treat production like a release. Default to a **preview**
deploy unless the user explicitly asked for production.

Prefer building from a clean git state. Use `--prebuilt` only if you ran
`vercel build` first and intend to ship that exact artifact.

---

## Step 7 — Verify (MCP + curl)

```yaml
Tool: list_deployments     # newest deployment for this project
Tool: get_deployment       # state should be READY; grab the URL + aliases
```

If the deployment state is `ERROR` or `CANCELED`, pull the build logs and surface
the failure — do not report success:

```yaml
Tool: get_deployment_build_logs    # for the failed deployment id
```

Then smoke-test the live URL:

```bash
curl -I https://<deployment-url>           # expect HTTP 200
```

Report the preview/production URL(s) and the deployment state for everything shipped.

---

## Rollback

To revert production to a previous good deployment:

```bash
vercel rollback <previous-deployment-url> ${VERCEL_SCOPE:+--scope "$VERCEL_SCOPE"}
# or: vercel promote <previous-deployment-url>
```

Confirm with the user first (same gate as a production deploy). Use the MCP
`list_deployments` to identify the last `READY` production deployment to roll back to.

---

## Rules

- Always run Step 0 first — never hardcode tokens or project IDs.
- MCP is connect/inspect/verify; the **CLI performs deploys**.
- **Default to preview.** `vercel --prod` requires explicit user confirmation (`APPLY=1` via the helper).
- Deploy from the app's root dir (this repo: `frontend/`) — confirm the framework preset via the MCP `get_project`.
- Env vars live on Vercel per-environment; browser vars need `NEXT_PUBLIC_`, secrets must not. Never print secret values.
- Run the project's tests before deploying. No green tests = no deploy unless the user explicitly confirms there are none.
- After deploy, verify the deployment state is `READY` (MCP) and the URL returns 200 before claiming success. On `ERROR`, fetch build logs.
- `.vercel/` and any pulled `.env.vercel.local` are local-only — never commit them.

---

## Error handling

| Condition | Action |
|-----------|--------|
| CLI not installed | Use `npx vercel`; or `npm i -g vercel` |
| MCP not authenticated | Run `authenticate`, share URL, STOP until the user authorizes |
| `vercel link` can't find project | Confirm `VERCEL_PROJECT_ID`/name against MCP `list_projects`; check `--scope` |
| Deploy state `ERROR` | Fetch `get_deployment_build_logs`; fix the build; never report success |
| Missing env var at build time | `vercel env add <NAME> <env>`; re-deploy |
| 401 / token expired | `vercel login` or refresh `VERCEL_TOKEN` |
| Wrong team / scope | Pass `--scope "$VERCEL_SCOPE"` matching the team that owns the project |
