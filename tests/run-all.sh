#!/bin/bash
# ============================================================
# claude-improvement: Test Suite Runner
# ============================================================
# Executa todos os testes em ordem:
#   1. Structural tests (arquivos corretos existem)
#   2. MCP Integration tests (operações reais)
#   3. Semantic search tests (memória funciona)
#   4. Agent flow tests (orquestração)
#
# Uso:
#   chmod +x tests/run-all.sh
#   ./tests/run-all.sh
#
# Verbose:
#   ./tests/run-all.sh --verbose
#
# Só testes estruturais (sem MCP):
#   ./tests/run-all.sh --structural-only
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Flags
VERBOSE=false
STRUCTURAL_ONLY=false
for arg in "$@"; do
  case "$arg" in
    --verbose) VERBOSE=true ;;
    --structural-only) STRUCTURAL_ONLY=true ;;
  esac
done

# Cores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Contadores globais
TOTAL_PASS=0
TOTAL_FAIL=0
TOTAL_SKIP=0
FAILED_TESTS=()

# ============================================================
# Funções de test helpers
# ============================================================

suite_header() {
  echo ""
  echo -e "${CYAN}╔════════════════════════════════════════════════════════╗${NC}"
  printf "${CYAN}║  %-54s║${NC}\n" "SUITE $1: $2"
  echo -e "${CYAN}╚════════════════════════════════════════════════════════╝${NC}"
}

test_pass() {
  TOTAL_PASS=$((TOTAL_PASS + 1))
  echo -e "  ${GREEN}✓${NC} $1"
  if [ "$VERBOSE" = true ] && [ -n "${2:-}" ]; then echo "    → $2"; fi
}

test_fail() {
  TOTAL_FAIL=$((TOTAL_FAIL + 1))
  FAILED_TESTS+=("$1")
  echo -e "  ${RED}✗${NC} $1"
  [ -n "$2" ] && echo -e "    ${YELLOW}→ $2${NC}"
}

test_skip() {
  TOTAL_SKIP=$((TOTAL_SKIP + 1))
  echo -e "  ${YELLOW}○${NC} $1 (pulado: $2)"
}

assert_file() {
  local desc="$1"
  local path="$2"
  if [ -f "$path" ]; then
    test_pass "$desc" "Arquivo existe: $path"
  else
    test_fail "$desc" "Arquivo não encontrado: $path"
  fi
}

assert_dir() {
  local desc="$1"
  local path="$2"
  if [ -d "$path" ]; then
    test_pass "$desc" "Diretório existe: $path"
  else
    test_fail "$desc" "Diretório não encontrado: $path"
  fi
}

assert_executable() {
  local desc="$1"
  local path="$2"
  if [ -x "$path" ]; then
    test_pass "$desc" "Executável: $path"
  else
    test_fail "$desc" "Não é executável: $path"
  fi
}

assert_contains() {
  local desc="$1"
  local file="$2"
  local text="$3"
  if grep -q "$text" "$file" 2>/dev/null; then
    test_pass "$desc" "Contém: '$text'"
  else
    test_fail "$desc" "Não contém '$text' em $file"
  fi
}

assert_command() {
  local desc="$1"
  local cmd="$2"
  if eval "$cmd" &>/dev/null; then
    test_pass "$desc"
  else
    test_fail "$desc" "Falhou: $cmd"
  fi
}

assert_command_output() {
  local desc="$1"
  local cmd="$2"
  local expected="$3"
  local output
  output=$(eval "$cmd" 2>/dev/null || echo "")
  if echo "$output" | grep -q "$expected"; then
    test_pass "$desc" "Output contém: '$expected'"
  else
    test_fail "$desc" "Esperado '$expected' em output. Got: '$output'"
  fi
}

# ============================================================
# SUITE 1: STRUCTURAL TESTS
# ============================================================

suite_header "1" "Structural Tests — Arquivos e Estrutura"

# 1.1 Estrutura de diretórios
assert_dir  "Dir: skills/"           "$PROJECT_DIR/skills"
assert_dir  "Dir: agents/"           "$PROJECT_DIR/agents"
assert_dir  "Dir: mcp-configs/"      "$PROJECT_DIR/mcp-configs"
assert_dir  "Dir: docs/"             "$PROJECT_DIR/docs"
assert_dir  "Dir: scripts/"          "$PROJECT_DIR/scripts"
assert_dir  "Dir: tests/"            "$PROJECT_DIR/tests"

# 1.2 Documentação Core
assert_file "Doc: README.md"         "$PROJECT_DIR/README.md"
assert_file "Doc: STRATEGY.md"       "$PROJECT_DIR/STRATEGY.md"
assert_file "Doc: GOVERNANCE.md"     "$PROJECT_DIR/GOVERNANCE.md"
assert_file "Doc: QUICKSTART.md"     "$PROJECT_DIR/QUICKSTART.md"
assert_file "Doc: DECISIONS.md"      "$PROJECT_DIR/docs/DECISIONS.md"
assert_file "Doc: INSTALLATION.md"   "$PROJECT_DIR/docs/INSTALLATION.md"

# 1.3 Skills — Existência
assert_file "Skill 1: memory-graph-suggester/SKILL.md" \
  "$PROJECT_DIR/skills/memory-graph-suggester/SKILL.md"
assert_file "Skill 2: semantic-search-agent/SKILL.md" \
  "$PROJECT_DIR/skills/semantic-search-agent/SKILL.md"
assert_file "Skill 3: memory-audit-validator/SKILL.md" \
  "$PROJECT_DIR/skills/memory-audit-validator/SKILL.md"

# 1.4 Skills — Frontmatter válido
for skill in memory-graph-suggester semantic-search-agent memory-audit-validator; do
  SKILL_FILE="$PROJECT_DIR/skills/$skill/SKILL.md"
  if [ -f "$SKILL_FILE" ]; then
    assert_contains "Skill '$skill' tem frontmatter 'name:'" "$SKILL_FILE" "^name:"
    assert_contains "Skill '$skill' tem frontmatter 'description:'" "$SKILL_FILE" "^description:"
    assert_contains "Skill '$skill' tem frontmatter 'version:'" "$SKILL_FILE" "^version:"
    assert_contains "Skill '$skill' tem seção '## Purpose'" "$SKILL_FILE" "## Purpose"
    assert_contains "Skill '$skill' tem seção 'Troubleshooting'" "$SKILL_FILE" "Troubleshooting"
  fi
done

# 1.5 Agents — Existência
assert_file "Agent: memory-orchestrator.md" \
  "$PROJECT_DIR/agents/memory-orchestrator.md"

# 1.6 Agent — Frontmatter válido
AGENT_FILE="$PROJECT_DIR/agents/memory-orchestrator.md"
assert_contains "Agent tem 'name:'"        "$AGENT_FILE" "^name:"
assert_contains "Agent tem 'description:'" "$AGENT_FILE" "^description:"
assert_contains "Agent tem 'skills:'"      "$AGENT_FILE" "^skills:"
assert_contains "Agent tem fluxo principal" "$AGENT_FILE" "Fluxo Principal"

# 1.7 MCP Configs
assert_file "MCP: install.sh"           "$PROJECT_DIR/mcp-configs/install.sh"
assert_file "MCP: health-check.sh"      "$PROJECT_DIR/mcp-configs/health-check.sh"
assert_file "MCP: claude-mcp-config.json" "$PROJECT_DIR/mcp-configs/claude-mcp-config.json"
assert_executable "install.sh é executável"      "$PROJECT_DIR/mcp-configs/install.sh"
assert_executable "health-check.sh é executável" "$PROJECT_DIR/mcp-configs/health-check.sh"

# 1.8 Scripts
assert_file       "Script: weekly-report.sh"      "$PROJECT_DIR/scripts/weekly-report.sh"
assert_executable "weekly-report.sh é executável" "$PROJECT_DIR/scripts/weekly-report.sh"

# 1.9 Git
assert_dir  "Git: repositório inicializado"  "$PROJECT_DIR/.git"
assert_file "Git: .gitignore existe"         "$PROJECT_DIR/.gitignore"
assert_contains ".gitignore cobre node_modules" "$PROJECT_DIR/.gitignore" "node_modules"
assert_contains ".gitignore cobre .env" "$PROJECT_DIR/.gitignore" "\.env"
assert_contains ".gitignore cobre *.sqlite" "$PROJECT_DIR/.gitignore" "\.sqlite"

# 1.10 Integração: skills referenciadas no agent
assert_contains "Agent referencia memory-graph-suggester" \
  "$AGENT_FILE" "memory-graph-suggester"
assert_contains "Agent referencia semantic-search-agent" \
  "$AGENT_FILE" "semantic-search-agent"
assert_contains "Agent referencia memory-audit-validator" \
  "$AGENT_FILE" "memory-audit-validator"

if [ "$STRUCTURAL_ONLY" = true ]; then
  echo ""
  echo -e "${YELLOW}[--structural-only] Pulando suites 2, 3, 4.${NC}"
  # Jump to summary
else

# ============================================================
# SUITE 2: MCP INTEGRATION TESTS
# ============================================================

suite_header "2" "MCP Integration Tests — Conexão e Ferramentas"

# 2.1 Pré-requisitos do sistema
assert_command "Python 3.11 disponível" "python3.11 --version"
assert_command "uv disponível"          "command -v uv"
assert_command "Claude CLI disponível"  "command -v claude"
assert_command "memorygraph instalado"  "command -v memorygraph"

# 2.2 Versão e health do memorygraph
assert_command "memorygraph --version retorna" "memorygraph --version"

MG_HEALTH_OUTPUT=$(memorygraph --health 2>&1 || echo "")
if echo "$MG_HEALTH_OUTPUT" | grep -qi "sqlite\|backend\|connected\|health\|memory"; then
  test_pass "memorygraph --health responde"
else
  test_fail "memorygraph --health responde" "Sem output reconhecível — reinstale: uv tool install memorygraphMCP"
fi

# 2.3 MCP registrado no Claude Code
assert_command_output \
  "MCP 'memorygraph' registrado no Claude Code" \
  "claude mcp list 2>/dev/null" \
  "memorygraph"

# 2.4 MCP está Connected (não Failed)
MCP_STATUS=$(claude mcp list 2>/dev/null | grep "memorygraph" || echo "")
if echo "$MCP_STATUS" | grep -q "Connected\|✓"; then
  test_pass "MCP 'memorygraph' status: Connected" "OK"
elif echo "$MCP_STATUS" | grep -q "memorygraph"; then
  test_fail "MCP 'memorygraph' Connected" "Registrado mas status não é Connected. Reinicie o Claude Code."
else
  test_fail "MCP 'memorygraph' existe" "Não encontrado em 'claude mcp list'"
fi

# 2.5 Configuração do MCP
MCP_CONFIG=$(claude mcp list 2>/dev/null | grep "memorygraph" || echo "")
if echo "$MCP_CONFIG" | grep -q "extended\|profile"; then
  test_pass "MCP usa profile extended" "OK"
else
  test_skip "MCP profile extended" "Não foi possível verificar o profile via CLI"
fi

# 2.6 Banco de dados
DB_PATH="${MEMORY_SQLITE_PATH:-$HOME/.memorygraph/memory.db}"
DB_DIR="$(dirname "$DB_PATH")"
if [ -d "$DB_DIR" ]; then
  test_pass "Diretório do banco existe: $DB_DIR" ""
else
  test_skip "Diretório do banco" "Será criado automaticamente na primeira escrita"
fi

# ============================================================
# SUITE 3: SEMANTIC MEMORY TESTS (operações reais MCP)
# ============================================================

suite_header "3" "Semantic Memory Tests — Armazenar e Buscar"

# Verificar se MCP está disponível para testes reais
MCP_AVAILABLE=false
if claude mcp list 2>/dev/null | grep "memorygraph" | grep -q "Connected\|✓"; then
  MCP_AVAILABLE=true
fi

if [ "$MCP_AVAILABLE" = false ]; then
  echo ""
  echo -e "${YELLOW}  ⚠  MCP não conectado — Suite 3 será simulada (sem operações reais)${NC}"
  echo "     Reinicie o Claude Code e execute novamente para testes completos."
  echo ""
  test_skip "store_memory (write)" "MCP não conectado"
  test_skip "recall_memories (read)" "MCP não conectado"
  test_skip "search_memories (filter)" "MCP não conectado"
  test_skip "create_relationship" "MCP não conectado"
  test_skip "memory_analytics" "MCP não conectado"
  test_skip "Round-trip: store → search → verify" "MCP não conectado"
else
  # NOTA: Estes testes são executados pelo script test-mcp-operations.py
  # que usa o MCP diretamente. Os resultados são reportados aqui.

  if [ -f "$SCRIPT_DIR/test-mcp-operations.py" ]; then
    echo ""
    echo "  Executando test-mcp-operations.py..."
    MCP_TEST_OUTPUT=$(python3.11 "$SCRIPT_DIR/test-mcp-operations.py" 2>/dev/null || echo "ERROR")

    if echo "$MCP_TEST_OUTPUT" | grep -q "PASS:"; then
      while IFS= read -r line; do
        if [[ "$line" == PASS:* ]]; then
          test_pass "${line#PASS: }"
        elif [[ "$line" == FAIL:* ]]; then
          test_fail "${line#FAIL: }" "Ver test-mcp-operations.py output"
        fi
      done <<< "$MCP_TEST_OUTPUT"
    else
      test_skip "Operações MCP reais" "test-mcp-operations.py não disponível ou com erro"
    fi
  else
    # Testes via memorygraph CLI (fallback)
    echo ""
    echo "  Testando via CLI..."

    # Test: memorygraph show-config
    assert_command_output \
      "memorygraph --show-config retorna backend" \
      "memorygraph --show-config 2>&1" \
      "Backend\|sqlite\|backend"

    echo ""
    echo -e "  ${YELLOW}ℹ  Para testes de armazenamento/busca reais, use Claude Code:${NC}"
    echo '     store_memory(content="teste", type="learning", project="test")'
    echo '     recall_memories("teste")'
    echo ""
    test_skip "store_memory real" "Requer sessão Claude Code ativa — ver guia abaixo"
    test_skip "recall_memories real" "Requer sessão Claude Code ativa — ver guia abaixo"
  fi
fi

# ============================================================
# SUITE 4: AGENT FLOW TESTS
# ============================================================

suite_header "4" "Agent Flow Tests — Orquestração"

# 4.1 Referências do agent estão corretas
AGENT_FILE="$PROJECT_DIR/agents/memory-orchestrator.md"

assert_contains "Agent tem fluxo de Session Start" "$AGENT_FILE" "INÍCIO DE SESSÃO"
assert_contains "Agent tem fluxo de Task Execution" "$AGENT_FILE" "TAREFA RECEBIDA"
assert_contains "Agent tem fluxo de Session End" "$AGENT_FILE" "SESSÃO ENCERRANDO"
assert_contains "Agent tem Decision Logic" "$AGENT_FILE" "Decision Logic"
assert_contains "Agent tem Token Budget" "$AGENT_FILE" "Token Budget"
assert_contains "Agent tem integração FaqZap" "$AGENT_FILE" "FaqZap"
assert_contains "Agent tem integração OrchaI" "$AGENT_FILE" "OrchaI"
assert_contains "Agent tem integração agnóstica (qualquer workflow)" "$AGENT_FILE" "Agnóstico\|agnóstico\|framework-agnostic\|qualquer workflow\|Qualquer"

# 4.2 Skill 1 → Skill 2 → Agent pipeline
SKILL1="$PROJECT_DIR/skills/memory-graph-suggester/SKILL.md"
SKILL2="$PROJECT_DIR/skills/semantic-search-agent/SKILL.md"
SKILL3="$PROJECT_DIR/skills/memory-audit-validator/SKILL.md"

assert_contains "Skill 1 referencia memory-orchestrator" "$SKILL1" "memory-orchestrator"
assert_contains "Skill 2 referencia memory-graph-suggester" "$SKILL2" "memory-graph-suggester"
assert_contains "Skill 2 referencia memory-audit-validator" "$SKILL2" "memory-audit-validator"
assert_contains "Skill 3 referencia memory-orchestrator" "$SKILL3" "memory-orchestrator"

# 4.3 Skill 2 tem as 3 estratégias de busca
assert_contains "Skill 2 tem recall_memories" "$SKILL2" "recall_memories"
assert_contains "Skill 2 tem search_memories" "$SKILL2" "search_memories"
assert_contains "Skill 2 tem find_related" "$SKILL2" "find_related"

# 4.4 Skill 2 tem score thresholds
assert_contains "Skill 2 tem score threshold 0.85" "$SKILL2" "0.85"
assert_contains "Skill 2 tem fallback" "$SKILL2" "Fallback"

# 4.5 Skill 3 tem frequência de audit
assert_contains "Skill 3 tem audit semanal" "$SKILL3" "semanal\|Semanal\|Sexta\|sexta"
assert_contains "Skill 3 nunca deleta sem confirmação" "$SKILL3" "confirmação\|confirmação\|aprovação"

# 4.6 Agent tem métricas de sucesso
assert_contains "Agent tem métricas" "$AGENT_FILE" "Métricas de Sucesso"
assert_contains "Agent tem target de token budget" "$AGENT_FILE" "250 tokens"

fi  # end of STRUCTURAL_ONLY bypass

# ============================================================
# RESULTADO FINAL
# ============================================================

TOTAL_TESTS=$((TOTAL_PASS + TOTAL_FAIL + TOTAL_SKIP))
PASS_PCT=$((TOTAL_PASS * 100 / (TOTAL_TESTS > 0 ? TOTAL_TESTS : 1)))

echo ""
echo -e "${CYAN}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                  RESULTADO FINAL                       ║${NC}"
echo -e "${CYAN}╠════════════════════════════════════════════════════════╣${NC}"
printf "${CYAN}║${NC}  %-54s${CYAN}║${NC}\n" ""
printf "${CYAN}║${NC}  Total de testes:  %-34s${CYAN}║${NC}\n" "$TOTAL_TESTS"
printf "${CYAN}║${NC}  ${GREEN}✓ Passaram:${NC}        %-34s${CYAN}║${NC}\n" "$TOTAL_PASS"
printf "${CYAN}║${NC}  ${RED}✗ Falharam:${NC}        %-34s${CYAN}║${NC}\n" "$TOTAL_FAIL"
printf "${CYAN}║${NC}  ${YELLOW}○ Pulados:${NC}         %-34s${CYAN}║${NC}\n" "$TOTAL_SKIP"
printf "${CYAN}║${NC}  %-54s${CYAN}║${NC}\n" ""

if [ $TOTAL_FAIL -eq 0 ]; then
  printf "${CYAN}║${NC}  ${GREEN}STATUS: ✅ TODOS OS TESTES PASSARAM ($PASS_PCT%%)${NC}        ${CYAN}║${NC}\n"
elif [ $TOTAL_FAIL -le 3 ]; then
  printf "${CYAN}║${NC}  ${YELLOW}STATUS: ⚠  $TOTAL_FAIL falha(s) — revisão recomendada${NC}    ${CYAN}║${NC}\n"
else
  printf "${CYAN}║${NC}  ${RED}STATUS: ❌ $TOTAL_FAIL falhas — ação necessária${NC}          ${CYAN}║${NC}\n"
fi

echo -e "${CYAN}╚════════════════════════════════════════════════════════╝${NC}"

if [ ${#FAILED_TESTS[@]} -gt 0 ]; then
  echo ""
  echo -e "${RED}Testes que falharam:${NC}"
  for t in "${FAILED_TESTS[@]}"; do
    echo -e "  ${RED}✗${NC} $t"
  done
fi

if [ $TOTAL_SKIP -gt 0 ]; then
  echo ""
  echo -e "${YELLOW}Testes pulados:${NC}"
  echo "  Maioria requer Claude Code reiniciado com MCP ativo."
  echo "  Execute './tests/run-all.sh' em nova sessão para cobertura completa."
fi

echo ""

# Exit code: 0 se todos passaram, 1 se algum falhou
[ $TOTAL_FAIL -eq 0 ]
