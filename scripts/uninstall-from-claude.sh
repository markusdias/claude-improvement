#!/bin/bash
# ============================================================
# claude-improvement: Uninstall from ~/.claude/
# ============================================================
# Remove skills e agents do Claude Code global.
# Backups automáticos são preservados (.bak-*).
#
# Uso:
#   ./scripts/uninstall-from-claude.sh
#   ./scripts/uninstall-from-claude.sh --dry-run
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

CLAUDE_HOME="${CLAUDE_HOME:-$HOME/.claude}"
CLAUDE_SKILLS_DIR="$CLAUDE_HOME/skills"
CLAUDE_AGENTS_DIR="$CLAUDE_HOME/agents"

DRY_RUN=false
for arg in "$@"; do
  [ "$arg" = "--dry-run" ] && DRY_RUN=true
done

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║   claude-improvement: Uninstall from ~/.claude/        ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

REMOVED=0

# Skills
for skill_dir in "$PROJECT_DIR/skills"/*/; do
  skill_name="$(basename "$skill_dir")"
  target="$CLAUDE_SKILLS_DIR/$skill_name"

  if [ -e "$target" ] || [ -L "$target" ]; then
    if [ "$DRY_RUN" = true ]; then
      echo -e "${YELLOW}[DRY]${NC} Remove: $target"
    else
      rm -rf "$target"
      echo -e "${GREEN}[OK]${NC}  Removed: $skill_name"
    fi
    REMOVED=$((REMOVED + 1))
  fi
done

# Agents
for agent_file in "$PROJECT_DIR/agents"/*.md; do
  agent_name="$(basename "$agent_file")"
  target="$CLAUDE_AGENTS_DIR/$agent_name"

  if [ -e "$target" ] || [ -L "$target" ]; then
    if [ "$DRY_RUN" = true ]; then
      echo -e "${YELLOW}[DRY]${NC} Remove: $target"
    else
      rm -f "$target"
      echo -e "${GREEN}[OK]${NC}  Removed: $agent_name"
    fi
    REMOVED=$((REMOVED + 1))
  fi
done

echo ""
if [ "$DRY_RUN" = true ]; then
  echo -e "${YELLOW}DRY RUN${NC} — $REMOVED item(s) seriam removidos"
else
  echo -e "${GREEN}✓${NC} $REMOVED item(s) removido(s) de ~/.claude/"
  echo ""
  echo "Backups preservados (se existirem): $CLAUDE_SKILLS_DIR/*.bak-*"
  echo ""
  echo "Para remover também o MCP memorygraph:"
  echo "  claude mcp remove memorygraph"
  echo "  uv tool uninstall memorygraphMCP"
fi
echo ""
