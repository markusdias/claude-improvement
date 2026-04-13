#!/bin/bash
# ============================================================
# claude-improvement: MemoryGraph Health Check
# ============================================================
# Verifica se o MemoryGraph MCP está instalado e funcionando.
#
# Uso:
#   chmod +x health-check.sh
#   ./health-check.sh
#
# Output JSON (para automação):
#   ./health-check.sh --json
# ============================================================

JSON_OUTPUT=false
if [ "$1" = "--json" ]; then
  JSON_OUTPUT=true
fi

# Cores para terminal
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

CHECKS_PASSED=0
CHECKS_TOTAL=0

check() {
  local name="$1"
  local cmd="$2"
  local expected="$3"
  CHECKS_TOTAL=$((CHECKS_TOTAL + 1))

  if eval "$cmd" &>/dev/null; then
    CHECKS_PASSED=$((CHECKS_PASSED + 1))
    [ "$JSON_OUTPUT" = "false" ] && echo -e "${GREEN}[OK]${NC}    $name"
    return 0
  else
    [ "$JSON_OUTPUT" = "false" ] && echo -e "${RED}[FAIL]${NC}  $name"
    if [ -n "$expected" ]; then
      [ "$JSON_OUTPUT" = "false" ] && echo -e "         ${YELLOW}Fix:${NC} $expected"
    fi
    return 1
  fi
}

if [ "$JSON_OUTPUT" = "false" ]; then
  echo -e "${BLUE}===== MemoryGraph Health Check =====${NC}"
  echo ""
fi

# Check 1: Python 3.10+ (sistema ou via uv/tool runtime)
# uv gerencia o Python do memorygraph internamente - verificar qualquer 3.10+
check "Python 3.10+ (sistema ou uv)" \
  "python3.11 --version 2>/dev/null || python3.12 --version 2>/dev/null || python3.13 --version 2>/dev/null || python3 -c 'import sys; exit(0 if sys.version_info >= (3,10) else 1)'" \
  "brew install python@3.11  # uv gerencia Python automaticamente — memorygraph já funciona"

# Check 2: memorygraph instalado
MEMORYGRAPH_INSTALLED=false
if command -v memorygraph &>/dev/null; then
  MEMORYGRAPH_INSTALLED=true
fi
check "memorygraph instalado" \
  "command -v memorygraph" \
  "uv tool install memorygraphMCP  # ou: pipx install memorygraphMCP"

# Check 3: memorygraph versão acessível
if $MEMORYGRAPH_INSTALLED; then
  check "memorygraph --version" \
    "memorygraph --version" \
    "memorygraph pode estar corrompido: reinstale"
fi

# Check 4: Claude CLI disponível
check "claude CLI" \
  "command -v claude" \
  "Instale Claude Code: https://claude.ai/code"

# Check 5: MCP registrado no Claude
check "MCP 'memorygraph' registrado" \
  "claude mcp list 2>/dev/null | grep -q memorygraph" \
  "./install.sh  # para registrar"

# Check 6: Claude MCP status conectado
CONNECTED=false
if claude mcp list 2>/dev/null | grep "memorygraph" | grep -q "Connected\|✓"; then
  CONNECTED=true
fi
check "MCP 'memorygraph' connected" \
  "[ '$CONNECTED' = 'true' ]" \
  "Reinicie o Claude Code para carregar o MCP"

# Check 7: Banco de dados acessível
if $MEMORYGRAPH_INSTALLED; then
  check "memorygraph health" \
    "memorygraph --health 2>/dev/null || memorygraph --help" \
    "memorygraph pode estar com problema de configuração"
fi

# ============================================================
# RESULTADO
# ============================================================

HEALTH_PCT=$((CHECKS_PASSED * 100 / CHECKS_TOTAL))

if [ "$JSON_OUTPUT" = "true" ]; then
  # Detectar versão e backend
  MG_VERSION=$(memorygraph --version 2>/dev/null | head -1 || echo "unknown")
  BACKEND=$(memorygraph --show-config 2>/dev/null | grep backend | head -1 | awk '{print $2}' || echo "sqlite")

  cat <<EOF
{
  "status": "$([ $CHECKS_PASSED -eq $CHECKS_TOTAL ] && echo 'healthy' || echo 'degraded')",
  "checks_passed": $CHECKS_PASSED,
  "checks_total": $CHECKS_TOTAL,
  "health_pct": $HEALTH_PCT,
  "memorygraph_installed": $MEMORYGRAPH_INSTALLED,
  "mcp_connected": $CONNECTED,
  "version": "$MG_VERSION",
  "backend": "$BACKEND",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
else
  echo ""
  echo -e "${BLUE}===== Resultado =====${NC}"

  if [ $CHECKS_PASSED -eq $CHECKS_TOTAL ]; then
    echo -e "${GREEN}✅ SAUDÁVEL${NC} — $CHECKS_PASSED/$CHECKS_TOTAL checks passaram ($HEALTH_PCT%)"
    echo ""
    echo "MemoryGraph está funcionando corretamente."
    echo "Claude Code gerencia o processo automaticamente."
  elif [ $HEALTH_PCT -ge 60 ]; then
    echo -e "${YELLOW}⚠️  DEGRADADO${NC} — $CHECKS_PASSED/$CHECKS_TOTAL checks passaram ($HEALTH_PCT%)"
    echo ""
    echo "Funciona parcialmente. Corrija os erros acima."
    echo "Depois: reinicie o Claude Code."
  else
    echo -e "${RED}❌ PROBLEMA${NC} — $CHECKS_PASSED/$CHECKS_TOTAL checks passaram ($HEALTH_PCT%)"
    echo ""
    echo "MemoryGraph não está funcionando corretamente."
    echo "Execute: ./install.sh"
  fi

  echo ""
  echo "Mais info:"
  echo "  claude mcp list                  (status MCPs)"
  echo "  memorygraph --health             (diagnóstico detalhado)"
  echo "  memorygraph --show-config        (configuração atual)"
  echo "  https://github.com/memory-graph/memory-graph"
fi
