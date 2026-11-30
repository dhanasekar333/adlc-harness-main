#!/usr/bin/env bash
#
# deploy.sh — guarded wrapper around the Vercel CLI.
#
# Used by the vercel-deploy skill. Preview is the safe default; production is
# gated behind APPLY=1 so a prod release is always a deliberate act.
#
# Usage:
#   deploy.sh preview                 # vercel  (unique preview URL)
#   deploy.sh prod                    # dry-info, then require APPLY=1 to ship prod
#
# Env:
#   APPLY=1                           # required to actually deploy to production
#   VERCEL_SCOPE                      # optional team slug → passed as --scope
#   VERCEL_TOKEN                      # optional → passed as --token (CI/non-interactive)
#
# Requires the Vercel CLI on PATH (or falls back to `npx vercel`).
set -euo pipefail

TARGET="${1:-preview}"

# Resolve the vercel binary (prefer installed, fall back to npx).
if command -v vercel >/dev/null 2>&1; then
  VC() { vercel "$@"; }
else
  echo "ℹ️  vercel CLI not on PATH — falling back to 'npx vercel'." >&2
  VC() { npx --yes vercel "$@"; }
fi

# Assemble optional flags.
FLAGS=()
[ -n "${VERCEL_SCOPE:-}" ] && FLAGS+=(--scope "$VERCEL_SCOPE")
[ -n "${VERCEL_TOKEN:-}" ] && FLAGS+=(--token "$VERCEL_TOKEN")

case "$TARGET" in
  preview)
    echo "▶ Deploying a PREVIEW to Vercel${VERCEL_SCOPE:+ (scope: $VERCEL_SCOPE)}..."
    VC "${FLAGS[@]}"
    ;;
  prod|production)
    echo "▶ Production target requested for scope '${VERCEL_SCOPE:-personal}'."
    if [ "${APPLY:-0}" != "1" ]; then
      echo "🛑 Production deploy NOT executed. This is a guarded operation."
      echo "   A prod deploy promotes new code to the live domain. To proceed, re-run with APPLY=1:"
      echo "     APPLY=1 $0 prod"
      exit 2
    fi
    echo "⚠️  APPLY=1 set — shipping to PRODUCTION."
    VC --prod "${FLAGS[@]}"
    echo "✅ Production deploy invoked. Verify the deployment is READY via the MCP get_deployment, then curl the URL."
    ;;
  *)
    echo "usage: $0 {preview|prod}" >&2
    exit 64
    ;;
esac
