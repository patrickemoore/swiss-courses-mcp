#!/usr/bin/env bash
# Publish server.json to the official MCP Registry, once per version.
# Runs in CI on main after a successful deploy; signs in with the job's GitHub OIDC token.
set -euo pipefail

PUBLISHER_VERSION="v1.8.24" # v1.8.25 shipped without binaries
REGISTRY="https://registry.modelcontextprotocol.io"

name="$(jq -r .name server.json)"
version="$(jq -r .version server.json)"

listed="$(curl -fsS -G "${REGISTRY}/v0/servers" --data-urlencode "search=${name}" | jq -r --arg n "$name" \
  '.servers[]? | (.server // .) | select(.name == $n) | .version')"
if grep -qxF "$version" <<<"$listed"; then
  echo "::notice::${name} ${version} is already in the MCP Registry"
  exit 0
fi

url="https://github.com/modelcontextprotocol/registry/releases/download/${PUBLISHER_VERSION}/mcp-publisher_linux_amd64.tar.gz"
curl -fsSL "$url" | tar xz mcp-publisher
./mcp-publisher login github-oidc
./mcp-publisher publish
echo "::notice::Published ${name} ${version} to the MCP Registry"
