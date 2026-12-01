---
name: supabase-migrations
description: Use when asked to connect to Supabase, create/run/apply database migrations, set up a Supabase schema, link a Supabase project, push schema changes, generate DB types, or audit DB security/perf advisors. Connects via the Supabase MCP server and performs ALL migrations with the Supabase CLI. Triggers on "supabase migration", "run migrations", "push schema to supabase", "link supabase project", "supabase db push", "create a table in supabase".
disable-model-invocation: true
---

# Supabase Migrations (MCP-connected, CLI-driven)

## Overview

Manages a project's Supabase database schema. Two responsibilities, two tools:

- **Connect & verify → Supabase MCP server.** Authenticate, discover the project,
  inspect tables/migrations, and run read-only advisors (security + performance)
  before and after changes.
- **Author & apply migrations → Supabase CLI.** Every schema change is a CLI
  migration file under `supabase/migrations/` applied with `supabase db push`
  (remote) or `supabase db reset` / `migration up` (local). **Migrations are
  NEVER applied through the MCP** — the MCP is read/verify only, per project
  convention, so the migration history stays in version control.

> THIS skill is the focused migration workflow. For RLS policy design and SQL style, follow the project's own conventions and
> the security checklist (`references/security-checklist.md`, which requires RLS on every new table).

---

## Prerequisites

### 1. Supabase CLI (the migration engine)

```bash
supabase --version || echo "MISSING"
```

If missing, install (do not install globally via `npm i -g supabase` — it's
unsupported). Prefer Homebrew on macOS, else the standalone script:

```bash
brew install supabase/tap/supabase        # macOS
# or run via npx without installing:        npx supabase <cmd>
```

The CLI needs an access token for non-interactive use. Either run `supabase login`
once, or export `SUPABASE_ACCESS_TOKEN` (a Personal Access Token from
https://supabase.com/dashboard/account/tokens).

### 2. Supabase MCP server (connect & verify)

The MCP server (`https://mcp.supabase.com/mcp`) requires OAuth. If its tools are
not yet available, start the flow and STOP for the user:

```yaml
Tool: mcp__plugin_supabase_supabase__authenticate
```

Share the returned authorization URL with the user. After they authorize, the
real tools load (`list_projects`, `get_project`, `list_tables`,
`list_migrations`, `get_advisors`, `generate_typescript_types`, …). If the
session returns a `localhost/callback?...` URL, pass it to
`mcp__plugin_supabase_supabase__complete_authentication`.

If the user cannot connect the MCP, you can still run CLI migrations, but skip
the MCP verify steps and say so.

### 3. Required `.env` entries

```bash
SUPABASE_PROJECT_REF=abcdefghijklmnop      # project ref (dashboard → Project Settings → General)
SUPABASE_DB_PASSWORD=...                    # database password (needed by `supabase link` / `db push`)
SUPABASE_ACCESS_TOKEN=sbp_...              # optional: CLI auth without interactive `supabase login`
```

Read them at the start of every run. If `SUPABASE_PROJECT_REF` is missing for a
remote operation, stop and ask the user to add it.

---

## Process Flow

```
1. Preflight     → CLI present? MCP authed? .env loaded?
2. Connect (MCP) → list_projects → confirm SUPABASE_PROJECT_REF → get_project
3. Init + Link   → supabase init (if no supabase/) ; supabase link --project-ref <ref>
4. Snapshot (MCP)→ list_tables + list_migrations + get_advisors  (record "before")
5. Author        → create supabase/migrations/<NNN>_<name>.sql (sequential prefix) ; write SQL
6. Apply (CLI)   → local: supabase db reset    |    remote: supabase db push  (GATED)
7. Verify (MCP)  → list_migrations (new one present?) + list_tables + get_advisors
8. Types         → supabase gen types typescript → frontend/src/lib/database.types.ts
9. Report        → before/after tables, applied migrations, advisor deltas
```

---

## Step 1 — Preflight

Check CLI (Prereq 1) and MCP (Prereq 2). Load `.env`:

```bash
[ -f .env ] && export $(grep -E '^SUPABASE_(PROJECT_REF|DB_PASSWORD|ACCESS_TOKEN)=' .env | xargs)
echo "PROJECT_REF = ${SUPABASE_PROJECT_REF:-❌ NOT SET}"
```

## Step 2 — Connect & confirm the project (MCP)

```yaml
Tool: list_projects        # from the Supabase MCP
```

Find the project whose `id`/ref matches `SUPABASE_PROJECT_REF`. Confirm name +
region with the user before any write. Fetch details:

```yaml
Tool: get_project
Args: { id: <SUPABASE_PROJECT_REF> }
```

## Step 3 — Initialize and link the local project

```bash
# Initialize the supabase/ directory if this repo has none
[ -d supabase ] || supabase init

# Link the local project to the remote (uses SUPABASE_DB_PASSWORD)
supabase link --project-ref "$SUPABASE_PROJECT_REF"
```

`supabase init` creates `supabase/config.toml` and `supabase/migrations/`.
Commit these to version control (they are NOT secrets).

## Step 4 — Snapshot the current state (MCP, read-only)

Record a "before" snapshot so the final report can show a diff:

```yaml
Tool: list_tables        # public schema tables + columns
Tool: list_migrations    # migration history already applied remotely
Tool: get_advisors       # type: "security"  AND  type: "performance"
```

## Step 5 — Author the migration (sequential `NNN_` naming)

**Naming convention (REQUIRED):** every migration file is named
`<NNN>_<snake_case_name>.sql` with a **zero-padded 3-digit sequential prefix** —
`001_init_schema.sql`, `002_add_requests_table.sql`, `003_enable_rls.sql`, …

This makes the order and the latest migration obvious at a glance, instead of the
CLI's default 14-digit UTC timestamp. Supabase sorts migrations lexicographically
by this prefix, so a consistent zero-padded sequence applies in the right order.

> ⚠️ Do not mix the two schemes. If `supabase/migrations/` already contains
> timestamp-named files, keep using timestamps (don't renumber applied files);
> only switch to `NNN_` for a fresh, empty migrations directory.

Determine the next number, then create the file:

```bash
# Next number = highest existing NNN prefix + 1, zero-padded to 3 digits.
LAST=$(ls supabase/migrations 2>/dev/null | grep -E '^[0-9]{3}_' | sort | tail -1 | cut -d_ -f1)
NEXT=$(printf "%03d" $(( 10#${LAST:-000} + 1 )))
NAME="<snake_case_name>"            # e.g. add_requests_table
touch "supabase/migrations/${NEXT}_${NAME}.sql"
echo "Created supabase/migrations/${NEXT}_${NAME}.sql"
```

> Do NOT use the bare `supabase migration new <name>` default for the prefix — it
> produces a timestamp. If you do run it, immediately rename the generated file to
> the next `NNN_<name>.sql` **before** applying it.

Write idempotent, reviewable SQL into that file. Follow the `supabase` plugin
skill / Postgres best-practices for:
- `create table ... ( ... )` with explicit PK, FKs, `not null`, defaults
- **Enable RLS** on every new table (`alter table ... enable row level security;`)
  and add explicit policies — never leave a table world-readable by default.
- Reversible where practical; destructive `drop`/`alter` called out for review.

**⛔ Never edit a migration file once it has been applied** (i.e. it appears in the
MCP `list_migrations` output or has been `db push`ed). Applied migrations are
immutable history — to change the schema, always add a NEW higher-numbered
migration. Editing an applied file causes drift between environments and breaks
teammates who already ran it.

## Step 6 — Apply migrations (CLI) — GATED

**Every migration MUST be applied to BOTH local and remote.** Applying to only one target causes schema drift. Always run 6a first, fix any errors, then 6b.

### 6a — Local development DB (safe, ephemeral)

```bash
supabase db reset          # re-applies ALL migrations onto a fresh local db + seed
# (or, to apply only pending without wiping: `supabase migration up`)
```

Verify local apply succeeds. If it fails, fix the migration SQL before proceeding to 6b. Never push a migration to remote that failed locally.

### 6b — Remote / linked project

**⛔ Remote apply gate (MANDATORY):** Before `supabase db push`, show the user
exactly which migration files will be applied and ask for explicit confirmation.
Treat a remote push like a production change.

```bash
supabase db push --dry-run     # preview the SQL/migrations that WOULD apply
# → show the output, then ask: reply `APPLY` to push, anything else aborts
supabase db push --password "$SUPABASE_DB_PASSWORD"   # only after the user replies APPLY
```

Never push to a remote project without the user's explicit `APPLY`. If the linked
project looks like production, say so and double-confirm.

**Common SQL errors to fix BEFORE pushing remote:**
| Error | Cause | Fix |
|---|---|---|
| `syntax error at or near "declare"` | `DECLARE` inside `do $$ begin` block | Replace `do $$` wrapper with bare `CREATE OR REPLACE FUNCTION` (already idempotent) |
| `functions in index predicate must be IMMUTABLE` | `now()` in partial index `WHERE` | Drop `now()` predicate; use `IS NOT NULL` and a sweep function for expiry |
| `pgp_sym_*` not found | Missing `extensions` in `search_path` | Add `SET search_path = public, extensions` to the function |
| Vault reference compile error | Vault extension absent locally | Prepend `SET check_function_bodies = false;` to the migration |

## Step 7 — Verify (MCP, read-only)

```yaml
Tool: list_migrations    # confirm the new migration timestamp is now present
Tool: list_tables        # confirm new tables/columns exist
Tool: get_advisors       # security + performance — compare against the Step 4 snapshot
```

If `get_advisors` reports new **security** findings (e.g. a table without RLS,
an exposed policy), STOP and surface them — do not consider the migration done.

## Step 8 — Generate TypeScript types (optional but recommended)

Keep the frontend in sync with the schema:

```bash
supabase gen types typescript --linked > frontend/src/lib/database.types.ts
# (or `--project-id "$SUPABASE_PROJECT_REF"`)
```

## Step 9 — Report

Summarize:
- Migrations created and applied (filenames + which target: local/remote)
- Table diff (before → after) from the MCP snapshots
- Advisor delta (new/resolved security & performance findings)
- Whether types were regenerated

---

## Safety rules

| Rule | Why |
|------|-----|
| MCP is read/verify only; CLI applies migrations | Keeps schema history in git, reviewable |
| Name files `NNN_<name>.sql` (zero-padded sequential) | Order + latest migration obvious at a glance |
| Apply local first (6a), then remote (6b) — both required | Drift between environments causes hard-to-debug mismatches |
| Fix local errors before pushing remote | Never push a migration that failed locally |
| `supabase db push` requires explicit user `APPLY` | Remote DB is shared / may be prod |
| Never edit an applied migration — add a new one | Migration history must be immutable |
| Enable RLS + policies on every new table | Default-open tables leak data |
| Never print/commit `SUPABASE_DB_PASSWORD` or access tokens | Credential hygiene |
| Re-run `get_advisors` after every apply | Catch RLS/security regressions immediately |

---

## Error handling

| Condition | Action |
|-----------|--------|
| CLI not installed | Install via brew or use `npx supabase`; never `npm i -g supabase` |
| MCP not authenticated | Run `authenticate`, share URL, STOP until user authorizes |
| `supabase link` fails (auth) | Check `SUPABASE_DB_PASSWORD` and `SUPABASE_ACCESS_TOKEN` / `supabase login` |
| `db push` reports drift | Run `supabase db pull` to capture remote-only changes as a migration first, review, then push |
| Advisor flags missing RLS | Add an RLS-enabling migration before declaring done |
| Project ref mismatch | Re-confirm `SUPABASE_PROJECT_REF` against `list_projects` output |
