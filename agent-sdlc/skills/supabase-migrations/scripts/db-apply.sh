#!/usr/bin/env bash
#
# db-apply.sh — guarded wrapper around Supabase CLI migration apply.
#
# Used by the supabase-migrations skill. Keeps the dangerous bits (remote push)
# behind an explicit confirmation and always dry-runs first.
#
# Usage:
#   db-apply.sh local                  # supabase db reset (wipes + re-applies local db)
#   db-apply.sh up                     # supabase migration up (apply pending locally, no wipe)
#   db-apply.sh remote                 # dry-run, then require APPLY=1 to push to linked project
#
# Env:
#   APPLY=1                            # required to actually run a remote push
#   SUPABASE_PROJECT_REF              # linked project ref (informational)
#
# Requires the Supabase CLI on PATH (or run via `npx supabase`).
set -euo pipefail

CMD="${1:-}"

# Resolve the supabase binary (prefer installed, fall back to npx).
if command -v supabase >/dev/null 2>&1; then
  SB() { supabase "$@"; }
else
  echo "ℹ️  supabase CLI not on PATH — falling back to 'npx supabase'." >&2
  SB() { npx --yes supabase "$@"; }
fi

case "$CMD" in
  local)
    echo "▶ supabase db reset  (local dev DB — this WIPES local data and re-applies all migrations)"
    SB db reset
    ;;
  up)
    echo "▶ supabase migration up  (apply pending migrations to local DB, no wipe)"
    SB migration up
    ;;
  remote)
    echo "▶ Previewing remote migrations for project '${SUPABASE_PROJECT_REF:-<unset>}'..."
    SB db push --dry-run
    echo ""
    if [ "${APPLY:-0}" != "1" ]; then
      echo "🛑 Remote push NOT executed. This is a guarded operation."
      echo "   Review the dry-run above. To actually push, re-run with APPLY=1:"
      echo "     APPLY=1 $0 remote"
      exit 2
    fi
    echo "⚠️  APPLY=1 set — pushing migrations to the LINKED (possibly production) project."
    SB db push
    echo "✅ Remote push complete. Re-run the MCP get_advisors check now."
    ;;
  *)
    echo "usage: $0 {local|up|remote}" >&2
    exit 64
    ;;
esac
