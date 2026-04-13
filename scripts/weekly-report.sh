#!/bin/bash
# ============================================================
# claude-improvement: Weekly Health Report
# ============================================================
# Gera relatório semanal de saúde do sistema MemoryGraph.
# Executar toda sexta-feira (Sprint Review).
#
# Uso:
#   chmod +x weekly-report.sh
#   ./weekly-report.sh
#
# Para salvar em arquivo:
#   ./weekly-report.sh > reports/week-$(date +%Y-%m-%d).txt
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
REPORTS_DIR="$PROJECT_DIR/reports"
DATE=$(date +"%Y-%m-%d")
WEEK=$(date +"%V")

# Criar pasta de reports
mkdir -p "$REPORTS_DIR"

# Cores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

separator() { echo "────────────────────────────────────────────────────────"; }

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║          CLAUDE IMPROVEMENT — WEEKLY REPORT            ║"
echo "║                                                        ║"
echo "║  Data: $DATE      Semana: $WEEK                ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# ============================================================
# 1. SYSTEM STATUS
# ============================================================
echo -e "${BLUE}1. STATUS DO SISTEMA${NC}"
separator

# Python
PYTHON_VERSION=$(python3 --version 2>/dev/null || echo "não encontrado")
echo "  Python:        $PYTHON_VERSION"

# uv
UV_VERSION=$(uv --version 2>/dev/null | head -1 || echo "não encontrado")
echo "  uv:            $UV_VERSION"

# MemoryGraph
if command -v memorygraph &>/dev/null; then
  MG_VERSION=$(memorygraph --version 2>/dev/null | head -1 || echo "versão desconhecida")
  echo -e "  MemoryGraph:   ${GREEN}✓${NC} $MG_VERSION"
else
  echo -e "  MemoryGraph:   ${RED}✗ não instalado${NC}"
fi

# Claude MCP
if claude mcp list 2>/dev/null | grep "memorygraph" | grep -q "Connected\|✓"; then
  echo -e "  MCP Status:    ${GREEN}✓ Connected${NC}"
elif claude mcp list 2>/dev/null | grep -q "memorygraph"; then
  echo -e "  MCP Status:    ${YELLOW}⚠ Registrado mas desconectado${NC}"
else
  echo -e "  MCP Status:    ${RED}✗ Não registrado${NC}"
fi

echo ""

# ============================================================
# 2. MEMORY DB STATUS
# ============================================================
echo -e "${BLUE}2. BANCO DE DADOS DE MEMÓRIA${NC}"
separator

DB_PATH="${MEMORY_SQLITE_PATH:-$HOME/.memorygraph/memory.db}"

if [ -f "$DB_PATH" ]; then
  DB_SIZE=$(du -sh "$DB_PATH" 2>/dev/null | cut -f1)
  DB_MODIFIED=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M" "$DB_PATH" 2>/dev/null || stat -c "%y" "$DB_PATH" 2>/dev/null | cut -d' ' -f1-2)
  echo -e "  Banco:         ${GREEN}✓ Existente${NC}"
  echo "  Tamanho:       $DB_SIZE"
  echo "  Última escrita: $DB_MODIFIED"
  echo "  Path:          $DB_PATH"
else
  echo -e "  Banco:         ${YELLOW}⚠ Não criado ainda${NC}"
  echo "  Path esperado: $DB_PATH"
  echo "  (Normal se nunca foi usado)"
fi

echo ""

# ============================================================
# 3. SKILLS STATUS
# ============================================================
echo -e "${BLUE}3. SKILLS STATUS${NC}"
separator

SKILLS_DIR="$PROJECT_DIR/skills"
TOTAL_SKILLS=0
READY_SKILLS=0

for skill_dir in "$SKILLS_DIR"/*/; do
  if [ -d "$skill_dir" ]; then
    SKILL_NAME=$(basename "$skill_dir")
    TOTAL_SKILLS=$((TOTAL_SKILLS + 1))

    if [ -f "$skill_dir/SKILL.md" ]; then
      READY_SKILLS=$((READY_SKILLS + 1))
      echo -e "  ${GREEN}✓${NC} $SKILL_NAME"
    else
      echo -e "  ${YELLOW}○${NC} $SKILL_NAME (SKILL.md faltando)"
    fi
  fi
done

if [ $TOTAL_SKILLS -eq 0 ]; then
  echo "  (nenhuma skill criada ainda)"
fi

echo ""

# ============================================================
# 4. AGENTS STATUS
# ============================================================
echo -e "${BLUE}4. AGENTS STATUS${NC}"
separator

AGENTS_DIR="$PROJECT_DIR/agents"
TOTAL_AGENTS=0
READY_AGENTS=0

for agent_file in "$AGENTS_DIR"/*.md; do
  if [ -f "$agent_file" ]; then
    AGENT_NAME=$(basename "$agent_file" .md)
    TOTAL_AGENTS=$((TOTAL_AGENTS + 1))
    READY_AGENTS=$((READY_AGENTS + 1))
    echo -e "  ${GREEN}✓${NC} $AGENT_NAME"
  fi
done

if [ $TOTAL_AGENTS -eq 0 ]; then
  echo "  (nenhum agent criado ainda)"
fi

echo ""

# ============================================================
# 5. GIT STATUS
# ============================================================
echo -e "${BLUE}5. GIT STATUS${NC}"
separator

cd "$PROJECT_DIR"

# Branch atual
BRANCH=$(git branch --show-current 2>/dev/null || echo "desconhecida")
echo "  Branch atual:  $BRANCH"

# Commits na semana
COMMITS_WEEK=$(git log --since="7 days ago" --oneline 2>/dev/null | wc -l | tr -d ' ')
echo "  Commits (7d):  $COMMITS_WEEK"

# Últimos 3 commits
echo "  Últimos commits:"
git log --oneline -3 2>/dev/null | while read line; do
  echo "    $line"
done

# Status
DIRTY=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
if [ "$DIRTY" -eq 0 ]; then
  echo -e "  Working tree:  ${GREEN}✓ Limpa${NC}"
else
  echo -e "  Working tree:  ${YELLOW}⚠ $DIRTY arquivos modificados${NC}"
fi

echo ""

# ============================================================
# 6. PHASE 1 PROGRESS
# ============================================================
echo -e "${BLUE}6. PROGRESSO PHASE 1${NC}"
separator

# Calcular semana atual do projeto
PROJECT_START="2026-04-14"
TODAY=$(date +%Y-%m-%d)
START_SECONDS=$(date -j -f "%Y-%m-%d" "$PROJECT_START" "+%s" 2>/dev/null || date -d "$PROJECT_START" "+%s" 2>/dev/null || echo 0)
TODAY_SECONDS=$(date +%s)
DAYS_ELAPSED=$(( (TODAY_SECONDS - START_SECONDS) / 86400 ))
CURRENT_SPRINT=$(( DAYS_ELAPSED / 7 + 1 ))

if [ $DAYS_ELAPSED -lt 0 ]; then
  echo "  Phase 1:       Ainda não iniciada (começa 2026-04-14)"
elif [ $DAYS_ELAPSED -le 28 ]; then
  echo "  Phase 1:       Semana $CURRENT_SPRINT/4 (Dia $DAYS_ELAPSED/28)"

  # Progress bar
  PROGRESS=$((DAYS_ELAPSED * 100 / 28))
  BARS=$((PROGRESS / 5))
  printf "  Progresso:     ["
  for ((i=0; i<20; i++)); do
    if [ $i -lt $BARS ]; then printf "#"; else printf "."; fi
  done
  printf "] %d%%\n" $PROGRESS
else
  echo "  Phase 1:       ✅ Concluída (ou além do prazo)"
fi

# Checkboxes de milestones
echo ""
echo "  Milestones:"

# Verificar existência de arquivos como proxy de progresso
[ -f "$PROJECT_DIR/mcp-configs/install.sh" ] && \
  echo -e "  ${GREEN}[x]${NC} Week 1: install.sh criado" || \
  echo -e "  ${YELLOW}[ ]${NC} Week 1: install.sh"

[ -f "$PROJECT_DIR/docs/INSTALLATION.md" ] && \
  echo -e "  ${GREEN}[x]${NC} Week 1: INSTALLATION.md criado" || \
  echo -e "  ${YELLOW}[ ]${NC} Week 1: INSTALLATION.md"

[ -f "$PROJECT_DIR/skills/memory-graph-suggester/SKILL.md" ] && \
  echo -e "  ${GREEN}[x]${NC} Week 2: Skill 1 criada (memory-graph-suggester)" || \
  echo -e "  ${YELLOW}[ ]${NC} Week 2: Skill 1 (memory-graph-suggester)"

[ -f "$PROJECT_DIR/skills/semantic-search-agent/SKILL.md" ] && \
  echo -e "  ${GREEN}[x]${NC} Week 3: Skill 2 criada (semantic-search-agent)" || \
  echo -e "  ${YELLOW}[ ]${NC} Week 3: Skill 2 (semantic-search-agent)"

[ -f "$PROJECT_DIR/skills/memory-audit-validator/SKILL.md" ] && \
  echo -e "  ${GREEN}[x]${NC} Week 3: Skill 3 criada (memory-audit-validator)" || \
  echo -e "  ${YELLOW}[ ]${NC} Week 3: Skill 3 (memory-audit-validator)"

[ -f "$PROJECT_DIR/agents/memory-orchestrator.md" ] && \
  echo -e "  ${GREEN}[x]${NC} Week 3: Agent criado (memory-orchestrator)" || \
  echo -e "  ${YELLOW}[ ]${NC} Week 3: Agent (memory-orchestrator)"

echo ""

# ============================================================
# 7. AÇÕES PARA A PRÓXIMA SEMANA
# ============================================================
echo -e "${BLUE}7. PRÓXIMOS PASSOS${NC}"
separator

if [ $DAYS_ELAPSED -lt 7 ]; then
  echo "  SPRINT 1 (Em andamento):"
  echo "  □ Instalar Python 3.10+ (brew install python@3.11)"
  echo "  □ Executar ./mcp-configs/install.sh"
  echo "  □ Verificar: claude mcp list | grep memorygraph"
  echo "  □ Reiniciar Claude Code"
  echo "  □ Teste: usar recall_memories('test')"
elif [ $DAYS_ELAPSED -lt 14 ]; then
  echo "  SPRINT 2 (Em andamento):"
  echo "  □ Testar Skill 1 no FaqZap"
  echo "  □ Testar Skill 1 no OrchaI"
  echo "  □ Documentar INTEGRATION_GUIDE.md"
  echo "  □ Criar Skill 2 (semantic-search-agent)"
elif [ $DAYS_ELAPSED -lt 21 ]; then
  echo "  SPRINT 3 (Em andamento):"
  echo "  □ Finalizar Skill 2 (semantic-search)"
  echo "  □ Criar Skill 3 (audit-validator)"
  echo "  □ Criar Agent (memory-orchestrator)"
elif [ $DAYS_ELAPSED -lt 28 ]; then
  echo "  SPRINT 4 (Em andamento):"
  echo "  □ Integrar com qualquer projeto (FaqZap, OrchaI, etc)"
  echo "  □ Criar release v0.1.0"
  echo "  □ Validar métricas: tokens, latência, uptime"
  echo "  □ Documentar retrospectiva"
else
  echo "  Phase 1 concluída! Próximo: Planejar Phase 2."
fi

echo ""

# ============================================================
# SUMÁRIO EXECUTIVO
# ============================================================
echo "╔════════════════════════════════════════════════════════╗"
echo "║                  SUMÁRIO EXECUTIVO                     ║"
echo "╠════════════════════════════════════════════════════════╣"

# Calcular saúde geral
HEALTH_SCORE=0
[ -f "$DB_PATH" ] && HEALTH_SCORE=$((HEALTH_SCORE + 30)) || HEALTH_SCORE=$((HEALTH_SCORE + 0))
command -v memorygraph &>/dev/null && HEALTH_SCORE=$((HEALTH_SCORE + 40)) || HEALTH_SCORE=$((HEALTH_SCORE + 0))
claude mcp list 2>/dev/null | grep "memorygraph" | grep -q "Connected\|✓" && \
  HEALTH_SCORE=$((HEALTH_SCORE + 30)) || HEALTH_SCORE=$((HEALTH_SCORE + 0))

if [ $HEALTH_SCORE -ge 90 ]; then
  STATUS_COLOR="${GREEN}"
  STATUS_TEXT="SAUDÁVEL"
elif [ $HEALTH_SCORE -ge 50 ]; then
  STATUS_COLOR="${YELLOW}"
  STATUS_TEXT="PARCIAL"
else
  STATUS_COLOR="${RED}"
  STATUS_TEXT="SETUP PENDENTE"
fi

printf "║  Status Geral:  "
echo -e "${STATUS_COLOR}${STATUS_TEXT}${NC} ($HEALTH_SCORE/100)"
echo "║  Skills:        $READY_SKILLS/$TOTAL_SKILLS prontas"
echo "║  Agents:        $READY_AGENTS/$TOTAL_AGENTS prontos"
echo "║  Commits (7d):  $COMMITS_WEEK"
echo "╚════════════════════════════════════════════════════════╝"

echo ""
echo "Report gerado: $DATE"
echo "Próximo review: próxima sexta-feira"
echo ""
