#!/usr/bin/env bash
# Call initialize and tools/list on a deployed MCP endpoint and check the tool list.
set -euo pipefail
url="$1"
headers=(-H "Content-Type: application/json" -H "Accept: application/json, text/event-stream")
init='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"smoke","version":"1"}}}'
curl -fsS --retry 5 --retry-delay 5 --retry-all-errors "${headers[@]}" -d "$init" "$url" | grep -q '"serverInfo"'
list='{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
tools="$(curl -fsS "${headers[@]}" -H "MCP-Protocol-Version: 2025-06-18" -d "$list" "$url")"
for tool in search_courses get_course list_universities; do
  grep -q "\"$tool\"" <<<"$tools" || {
    echo "missing tool $tool"; exit 1
  }
done
echo "smoke test passed: $url"
