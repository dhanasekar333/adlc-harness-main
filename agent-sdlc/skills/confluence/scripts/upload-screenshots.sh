#!/usr/bin/env bash
# upload-screenshots.sh — Upload Playwright evidence PNGs as Confluence page attachments.
#
# Usage:
#   ./upload-screenshots.sh <confluence_page_id> <evidence_dir>
#
# Output (stdout): one line per successfully uploaded file:
#   <filename> <fileId-UUID> <collectionName>
#
# Use fileId + collectionName directly in ADF mediaSingle nodes — NOT the attXXX content ID.
#
# Example:
#   ./upload-screenshots.sh 123456 docs/CR-6/evidence
#   01-login.png e13bd3d8-a1ed-4195-8495-0c495a5bc280 contentId-123456
#   02-assign.png 83b5c037-4ad4-4d92-bf31-eebf81899fc0 contentId-123456
#
# Required .env vars:
#   JIRA_SPACE_URL         e.g. https://yourorg.atlassian.net
#   CONFLUENCE_TOKEN       Atlassian API token
#   CONFLUENCE_USER_EMAIL  Email address for the Atlassian account that owns the token

set -euo pipefail

PAGE_ID="${1:?Error: confluence page_id required as first argument}"
EVIDENCE_DIR="${2:?Error: evidence_dir required as second argument}"

# Load .env from project root
PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
ENV_FILE="$PROJECT_ROOT/.env"

if [ -f "$ENV_FILE" ]; then
  while IFS= read -r line || [[ -n "$line" ]]; do
    key="${line%%=*}"
    value="${line#*=}"
    case "$key" in
      CONFLUENCE_TOKEN|CONFLUENCE_USER_EMAIL|JIRA_SPACE_URL)
        export "$key=$value"
        ;;
    esac
  done < "$ENV_FILE"
fi

: "${JIRA_SPACE_URL:?JIRA_SPACE_URL not set — add to .env}"
: "${CONFLUENCE_TOKEN:?CONFLUENCE_TOKEN not set — add to .env}"
: "${CONFLUENCE_USER_EMAIL:?CONFLUENCE_USER_EMAIL not set — add to .env}"

API_URL="${JIRA_SPACE_URL%/}/wiki/rest/api/content/${PAGE_ID}/child/attachment"
AUTH_HEADER="Authorization: Basic $(printf '%s:%s' "$CONFLUENCE_USER_EMAIL" "$CONFLUENCE_TOKEN" | base64)"

shopt -s nullglob
PNGS=("$EVIDENCE_DIR"/*.png)

if [ ${#PNGS[@]} -eq 0 ]; then
  echo "No PNG files found in $EVIDENCE_DIR" >&2
  exit 0
fi

for PNG in "${PNGS[@]}"; do
  FILENAME=$(basename "$PNG")

  RESPONSE=$(curl -sf -X POST "$API_URL" \
    -H "$AUTH_HEADER" \
    -H "X-Atlassian-Token: no-check" \
    -F "file=@${PNG};type=image/png" \
    -F "comment=Playwright evidence — ${FILENAME}" \
    2>&1) || {
      echo "  SKIP $FILENAME — curl failed: $RESPONSE" >&2
      continue
    }

  # Extract fileId (media UUID) and collectionName — required for ADF mediaSingle nodes
  # attXXX content IDs do NOT work in ADF; fileId UUID is the correct identifier
  FILE_ID=$(printf '%s' "$RESPONSE" \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['extensions']['fileId'])" 2>/dev/null)
  COLLECTION=$(printf '%s' "$RESPONSE" \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['results'][0]['extensions']['collectionName'])" 2>/dev/null)

  if [ -z "$FILE_ID" ]; then
    echo "  SKIP $FILENAME — could not parse fileId from response" >&2
    echo "  Response: $RESPONSE" >&2
    continue
  fi

  printf '%s %s %s\n' "$FILENAME" "$FILE_ID" "${COLLECTION:-contentId-${PAGE_ID}}"
done
