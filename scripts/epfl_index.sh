#!/usr/bin/env bash
# Rebuild the EPFL course index and publish it as the `epfl-index` release asset.
# Daily on the schedule; on a push to main only when the release is missing or the builder changed.
set -euo pipefail

TAG="epfl-index"
builder="src/swiss_courses_mcp/adapters/epfl/index.py src/swiss_courses_mcp/adapters/epfl/studyplan.py"

if [ "${EVENT:-}" = "push" ] && gh release view "$TAG" >/dev/null 2>&1; then
  # shellcheck disable=SC2086 # word-splitting the file list is intended
  if [ -z "${BEFORE:-}" ] || git diff --quiet "$BEFORE" HEAD -- $builder 2>/dev/null; then
    echo "::notice::EPFL index is current; the builder did not change"
    exit 0
  fi
fi

uv run python -m swiss_courses_mcp.adapters.epfl.index epfl-index.json
count="$(jq '.courses | length' epfl-index.json)"
if ! gh release view "$TAG" >/dev/null 2>&1; then
  gh release create "$TAG" --title "EPFL course index" --latest=false \
    --notes "Rebuilt daily from edu.epfl.ch study plans by CI. Read by the EPFL adapter."
fi
gh release upload "$TAG" epfl-index.json --clobber
echo "::notice::Published the EPFL index with ${count} courses"
