#!/bin/bash
# ============================================================
# claude-improvement: Unified Status Dashboard
# ============================================================
# Mostra status completo do sistema em um único comando.
#
# Uso:
#   ./scripts/status.sh              # Human readable
#   ./scripts/status.sh --json       # JSON for automation
#   ./scripts/status.sh --short      # One-line summary
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

FORMAT="human"
for arg in "$@"; do
  case "$arg" in
    --json) FORMAT="json" ;;
    --short) FORMAT="short" ;;
  esac
done

# Cores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# ============================================================
# Coletar dados
# ============================================================

# Python
PYTHON_VERSION=$(python3.11 --version 2>/dev/null | head -1 || python3 --version 2>/dev/null || echo "not found")

# uv
UV_VERSION=$(uv --version 2>/dev/null | head -1 || echo "not found")

# MemoryGraph
if command -v memorygraph &>/dev/null; then
  MG_VERSION=$(memorygraph --version 2>/dev/null | head -1 || echo "?")
  MG_INSTALLED=true
else
  MG_VERSION="not installed"
  MG_INSTALLED=false
fi

# MCP Status
MCP_STATUS="not registered"
if claude mcp list 2>/dev/null | grep -q "memorygraph"; then
  if claude mcp list 2>/dev/null | grep "memorygraph" | grep -q "Connected\|✓"; then
    MCP_STATUS="connected"
  else
    MCP_STATUS="registered but not connected"
  fi
fi

# Database
DB_PATH="${MEMORY_SQLITE_PATH:-$HOME/.memorygraph/memory.db}"
if [ -f "$DB_PATH" ]; then
  DB_SIZE=$(du -h "$DB_PATH" 2>/dev/null | cut -f1)
  DB_EXISTS=true
else
  DB_SIZE="not created"
  DB_EXISTS=false
fi

# Installed in ~/.claude/
CLAUDE_SKILLS_INSTALLED=0
CLAUDE_AGENTS_INSTALLED=0
for skill_dir in "$PROJECT_DIR/skills"/*/; do
  skill_name="$(basename "$skill_dir")"
  [ -e "$HOME/.claude/skills/$skill_name" ] && CLAUDE_SKILLS_INSTALLED=$((CLAUDE_SKILLS_INSTALLED + 1))
done
for agent_file in "$PROJECT_DIR/agents"/*.md; do
  agent_name="$(basename "$agent_file")"
  [ -e "$HOME/.claude/agents/$agent_name" ] && CLAUDE_AGENTS_INSTALLED=$((CLAUDE_AGENTS_INSTALLED + 1))
done

TOTAL_SKILLS=$(find "$PROJECT_DIR/skills" -name "SKILL.md" 2>/dev/null | wc -l | tr -d ' ')
TOTAL_AGENTS=$(find "$PROJECT_DIR/agents" -name "*.md" 2>/dev/null | wc -l | tr -d ' ')

# Git
cd "$PROJECT_DIR" 2>/dev/null
GIT_BRANCH=$(git branch --show-current 2>/dev/null || echo "?")
GIT_COMMITS=$(git log --oneline 2>/dev/null | wc -l | tr -d ' ')
GIT_DIRTY=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
GIT_LAST_COMMIT=$(git log -1 --format='%h %s' 2>/dev/null || echo "?")

# Health score (0-100)
HEALTH=0
[ "$MG_INSTALLED" = true ] && HEALTH=$((HEALTH + 30))
[ "$MCP_STATUS" = "connected" ] && HEALTH=$((HEALTH + 30))
[ "$DB_EXISTS" = true ] && HEALTH=$((HEALTH + 20))
[ "$CLAUDE_SKILLS_INSTALLED" -gt 0 ] && HEALTH=$((HEALTH + 10))
[ "$CLAUDE_AGENTS_INSTALLED" -gt 0 ] && HEALTH=$((HEALTH + 10))

# ============================================================
# Output
# ============================================================

if [ "$FORMAT" = "json" ]; then
  cat <<EOF
{
  "health_score": $HEALTH,
  "python": "$PYTHON_VERSION",
  "uv": "$UV_VERSION",
  "memorygraph": {
    "installed": $MG_INSTALLED,
    "version": "$MG_VERSION"
  },
  "mcp": {
    "status": "$MCP_STATUS"
  },
  "database": {
    "exists": $DB_EXISTS,
    "path": "$DB_PATH",
    "size": "$DB_SIZE"
  },
  "skills": {
    "total": $TOTAL_SKILLS,
    "installed_in_claude": $CLAUDE_SKILLS_INSTALLED
  },
  "agents": {
    "total": $TOTAL_AGENTS,
    "installed_in_claude": $CLAUDE_AGENTS_INSTALLED
  },
  "git": {
    "branch": "$GIT_BRANCH",
    "commits": $GIT_COMMITS,
    "dirty": $GIT_DIRTY,
    "last_commit": "$GIT_LAST_COMMIT"
  },
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
elif [ "$FORMAT" = "short" ]; then
  if [ $HEALTH -ge 90 ]; then
    STATUS_COLOR="${GREEN}"
    STATUS_ICON="✅"
  elif [ $HEALTH -ge 60 ]; then
    STATUS_COLOR="${YELLOW}"
    STATUS_ICON="⚠"
  else
    STATUS_COLOR="${RED}"
    STATUS_ICON="✗"
  fi

  printf "${STATUS_COLOR}${STATUS_ICON} claude-improvement: %d/100${NC} | MCP: %s | Skills: %d/%d installed | DB: %s\n" \
    "$HEALTH" "$MCP_STATUS" "$CLAUDE_SKILLS_INSTALLED" "$TOTAL_SKILLS" "$DB_SIZE"
else
  # Human format
  echo ""
  echo -e "${CYAN}╔════════════════════════════════════════════════════════╗${NC}"
  echo -e "${CYAN}║         CLAUDE IMPROVEMENT — STATUS DASHBOARD          ║${NC}"
  echo -e "${CYAN}╚════════════════════════════════════════════════════════╝${NC}"
  echo ""

  # Health
  if [ $HEALTH -ge 90 ]; then
    echo -e "  ${GREEN}● HEALTHY${NC} ($HEALTH/100)"
  elif [ $HEALTH -ge 60 ]; then
    echo -e "  ${YELLOW}● PARTIAL${NC} ($HEALTH/100)"
  else
    echo -e "  ${RED}● SETUP NEEDED${NC} ($HEALTH/100)"
  fi
  echo ""

  # System
  echo -e "${BLUE}SYSTEM${NC}"
  printf "  %-20s %s\n" "Python:" "$PYTHON_VERSION"
  printf "  %-20s %s\n" "uv:" "$UV_VERSION"
  echo ""

  # MemoryGraph
  echo -e "${BLUE}MEMORYGRAPH${NC}"
  if [ "$MG_INSTALLED" = true ]; then
    printf "  %-20s ${GREEN}✓${NC} $MG_VERSION\n" "Binary:"
  else
    printf "  %-20s ${RED}✗${NC} not installed\n" "Binary:"
  fi

  case "$MCP_STATUS" in
    connected)
      printf "  %-20s ${GREEN}✓${NC} connected\n" "MCP Status:"
      ;;
    "registered but not connected")
      printf "  %-20s ${YELLOW}⚠${NC} registered but not connected (restart Claude Code)\n" "MCP Status:"
      ;;
    *)
      printf "  %-20s ${RED}✗${NC} not registered\n" "MCP Status:"
      ;;
  esac
  echo ""

  # Database
  echo -e "${BLUE}DATABASE${NC}"
  if [ "$DB_EXISTS" = true ]; then
    printf "  %-20s ${GREEN}✓${NC} $DB_SIZE\n" "Size:"
    printf "  %-20s %s\n" "Path:" "$DB_PATH"
  else
    printf "  %-20s ${YELLOW}⚠${NC} not created yet\n" "Status:"
    printf "  %-20s %s\n" "Expected at:" "$DB_PATH"
  fi
  echo ""

  # Skills & Agents
  echo -e "${BLUE}SKILLS & AGENTS${NC}"
  printf "  %-20s %s/%s installed in ~/.claude/skills/\n" "Skills:" "$CLAUDE_SKILLS_INSTALLED" "$TOTAL_SKILLS"
  printf "  %-20s %s/%s installed in ~/.claude/agents/\n" "Agents:" "$CLAUDE_AGENTS_INSTALLED" "$TOTAL_AGENTS"

  if [ "$CLAUDE_SKILLS_INSTALLED" -eq 0 ]; then
    echo -e "  ${YELLOW}Not installed globally.${NC} Run: ./scripts/install-to-claude.sh"
  fi
  echo ""

  # Git
  echo -e "${BLUE}GIT${NC}"
  printf "  %-20s %s\n" "Branch:" "$GIT_BRANCH"
  printf "  %-20s %s commits\n" "History:" "$GIT_COMMITS"
  if [ "$GIT_DIRTY" -gt 0 ]; then
    printf "  %-20s ${YELLOW}⚠${NC} %s file(s) modified\n" "Working tree:" "$GIT_DIRTY"
  else
    printf "  %-20s ${GREEN}✓${NC} clean\n" "Working tree:"
  fi
  printf "  %-20s %s\n" "Last commit:" "$GIT_LAST_COMMIT"
  echo ""

  # Quick actions
  echo -e "${BLUE}QUICK ACTIONS${NC}"
  if [ $HEALTH -lt 100 ]; then
    [ "$MG_INSTALLED" = false ] && echo "  • Install MemoryGraph: ./mcp-configs/install.sh"
    [ "$MCP_STATUS" != "connected" ] && echo "  • Restart Claude Code (MCP may need reload)"
    [ "$CLAUDE_SKILLS_INSTALLED" -eq 0 ] && echo "  • Install skills globally: ./scripts/install-to-claude.sh"
  else
    echo -e "  ${GREEN}All systems operational!${NC}"
    echo "  • Run tests: ./tests/run-all.sh"
    echo "  • Weekly report: ./scripts/weekly-report.sh"
    echo "  • Benchmark: ./scripts/benchmark.sh"
  fi
  echo ""
fi
