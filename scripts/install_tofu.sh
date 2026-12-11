#!/usr/bin/env bash
# Install pinned OpenTofu and TFLint from their GitHub releases into ~/.local/bin.
set -euo pipefail
TOFU=1.9.0; TFLINT=0.55.0
mkdir -p "$HOME/.local/bin" && cd "$(mktemp -d)"
curl -fsSLo tofu.zip "https://github.com/opentofu/opentofu/releases/download/v${TOFU}/tofu_${TOFU}_linux_amd64.zip"
curl -fsSLo tflint.zip "https://github.com/terraform-linters/tflint/releases/download/v${TFLINT}/tflint_linux_amd64.zip"
unzip -oq tofu.zip tofu -d "$HOME/.local/bin" && unzip -oq tflint.zip -d "$HOME/.local/bin"
echo "$HOME/.local/bin" >> "$GITHUB_PATH"
