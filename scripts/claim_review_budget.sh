#!/usr/bin/env bash
# A paid window opens only after the caller has persisted this reservation.
set -euo pipefail

edition=${1:?}
artifact=${2:?}
reservation=${3:?}
if [[ "$edition" != "$(date +%F)" ]] ||
   ! count=$(gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts" -f "name=$artifact" --jq .total_count 2>/dev/null) ||
   ! [[ "$count" =~ ^(0|[1-9][0-9]*)$ ]]; then
  echo "::warning::无法核对审核预约，继续发布初筛版本"
  exit 0
fi
if [[ "$count" == 0 ]]; then
  printf '%s\n' "$edition" > "$reservation"
  echo "allowed=true" >> "$GITHUB_OUTPUT"
fi
