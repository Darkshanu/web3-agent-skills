#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/Darkshanu/web3-agent-skills.git"
ARCHIVE_URL="https://github.com/Darkshanu/web3-agent-skills/archive/refs/heads/main.tar.gz"
INSTALL_HOME="$HOME/.web3-agent-skills"

if [[ -n "${BASH_SOURCE[0]:-}" && -d "$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)/skills" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
else
  SCRIPT_DIR="$INSTALL_HOME"
  if command -v git >/dev/null 2>&1; then
    if [[ -d "$INSTALL_HOME/.git" ]]; then
      git -C "$INSTALL_HOME" pull --ff-only >/dev/null 2>&1 || true
    else
      rm -rf "$INSTALL_HOME"
      git clone --depth 1 "$REPO_URL" "$INSTALL_HOME"
    fi
  else
    TMP_DIR="$(mktemp -d)"
    curl -fsSL "$ARCHIVE_URL" | tar -xz -C "$TMP_DIR"
    rm -rf "$INSTALL_HOME"
    mv "$TMP_DIR/web3-agent-skills-main" "$INSTALL_HOME"
    rm -rf "$TMP_DIR"
  fi
fi

SKILLS_SRC="$SCRIPT_DIR/skills"
TARGETS=(
  "$HOME/.claude/skills"
  "$HOME/.cursor/skills"
  "$HOME/.gemini/skills"
  "$HOME/.gemini/antigravity/skills"
)

echo "Installing Web3 Agent Skills from $SCRIPT_DIR..."
for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for skill_dir in "$SKILLS_SRC"/*; do
    skill_name="$(basename "$skill_dir")"
    rm -rf "$target/$skill_name"
    cp -R "$skill_dir" "$target/$skill_name"
  done
  echo "  -> Installed skills into $target"
done

echo ""
echo "Done! Add the MCP server to your agent config using:"
echo "  python3 $SCRIPT_DIR/cli.py --mcp"
