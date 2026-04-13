#!/bin/bash
# ================================================================
# memory-graph: Instalação Completa Automática
# ================================================================
# Instala TUDO que o sistema precisa em uma única execução:
#   1. memorygraphMCP (servidor de memória semântica)
#   2. Registro no Claude Code (MCP global)
#   3. Skills e Agents globais (~/.claude/)
#   4. Hooks automáticos (memory_context_injector.py)
#   5. Verificação final
#
# USO:
#   ./install-all.sh
#   ./install-all.sh --no-hooks     # instala sem hooks automáticos
#   ./install-all.sh --dry-run      # só mostra o que faria
#
# PRÉ-REQUISITOS:
#   - macOS (Apple Silicon ou Intel)
#   - Python 3.10+ (instala automaticamente via brew se necessário)
#   - uv ou pipx (instala automaticamente)
#   - Claude Code CLI (https://claude.ai/code)
# ================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOOKS_SOURCE="$SCRIPT_DIR/hooks"
CLAUDE_HOME="${CLAUDE_HOME:-$HOME/.claude}"

# Flags
INSTALL_HOOKS=true
DRY_RUN=false

for arg in "$@"; do
  case "$arg" in
    --no-hooks)  INSTALL_HOOKS=false ;;
    --dry-run)   DRY_RUN=true ;;
    --help|-h)
      head -30 "$0"
      exit 0
      ;;
  esac
done

# ---- Cores ----
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

log_info()    { echo -e "${BLUE}[INFO]${NC}  $1"; }
log_ok()      { echo -e "${GREEN}[✓]${NC}    $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC}  $1"; }
log_error()   { echo -e "${RED}[✗]${NC}    $1"; }
log_section() { echo -e "\n${CYAN}${BOLD}════ $1 ════${NC}"; }
log_dry()     { echo -e "${YELLOW}[DRY]${NC}   $1"; }

run() {
  if [ "$DRY_RUN" = true ]; then
    log_dry "$*"
  else
    "$@"
  fi
}

# ================================================================
# BANNER
# ================================================================
echo ""
echo -e "${CYAN}${BOLD}"
echo "  ╔═══════════════════════════════════════════════╗"
echo "  ║  memory-graph: Instalação Completa Automática ║"
echo "  ╚═══════════════════════════════════════════════╝"
echo -e "${NC}"
echo "  Projeto: $SCRIPT_DIR"
echo "  Claude:  $CLAUDE_HOME"
echo ""

ERRORS=0
WARNINGS=0

# ================================================================
# ETAPA 1: PRÉ-REQUISITOS
# ================================================================
log_section "Verificando Pré-Requisitos"

# Python 3.10+
PYTHON_CMD=""
for py in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$py" &>/dev/null; then
    MAJOR=$("$py" -c "import sys; print(sys.version_info.major)")
    MINOR=$("$py" -c "import sys; print(sys.version_info.minor)")
    if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 10 ]; then
      PYTHON_CMD="$py"
      log_ok "Python $MAJOR.$MINOR encontrado ($py)"
      break
    fi
  fi
done

if [ -z "$PYTHON_CMD" ]; then
  log_warn "Python 3.10+ não encontrado. Tentando instalar via Homebrew..."
  if command -v brew &>/dev/null; then
    run brew install python@3.11
    PYTHON_CMD="python3.11"
    log_ok "Python 3.11 instalado via Homebrew"
  else
    log_error "Homebrew não encontrado. Instale Python 3.10+ manualmente:"
    echo "         brew install python@3.11"
    echo "         ou: https://www.python.org/downloads/"
    ERRORS=$((ERRORS + 1))
  fi
fi

# uv ou pipx
INSTALLER=""
if command -v uv &>/dev/null; then
  log_ok "uv encontrado: $(uv --version | head -1)"
  INSTALLER="uv"
elif command -v pipx &>/dev/null; then
  log_ok "pipx encontrado: $(pipx --version)"
  INSTALLER="pipx"
else
  log_warn "uv/pipx não encontrado. Instalando uv..."
  if [ "$DRY_RUN" = false ]; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
    if command -v uv &>/dev/null; then
      log_ok "uv instalado com sucesso"
      INSTALLER="uv"
    else
      log_error "Falha ao instalar uv. Instale manualmente: https://github.com/astral-sh/uv"
      ERRORS=$((ERRORS + 1))
    fi
  else
    log_dry "curl -LsSf https://astral.sh/uv/install.sh | sh"
    INSTALLER="uv (simulado)"
  fi
fi

# Claude CLI
if command -v claude &>/dev/null; then
  log_ok "Claude CLI: $(claude --version 2>/dev/null | head -1)"
else
  log_error "Claude CLI não encontrado. Instale em: https://claude.ai/code"
  ERRORS=$((ERRORS + 1))
fi

if [ "$ERRORS" -gt 0 ]; then
  echo ""
  log_error "$ERRORS pré-requisito(s) faltando. Corrija e tente novamente."
  exit 1
fi

# ================================================================
# ETAPA 2: INSTALAR MEMORYGRAPHMCP
# ================================================================
log_section "Instalando MemoryGraph MCP"

SKIP_MCP_INSTALL=false
if command -v memorygraph &>/dev/null; then
  CURRENT_VERSION=$(memorygraph --version 2>/dev/null || echo "desconhecida")
  log_ok "memorygraphMCP já instalado: $CURRENT_VERSION"

  if [ "$DRY_RUN" = false ]; then
    read -p "  Atualizar para a versão mais recente? [s/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Ss]$ ]]; then
      if [ "$INSTALLER" = "uv" ]; then
        run uv tool upgrade memorygraphMCP
      else
        run pipx upgrade memorygraphMCP
      fi
      log_ok "memorygraphMCP atualizado"
    else
      SKIP_MCP_INSTALL=true
      log_info "Pulando atualização"
    fi
  else
    log_dry "Verificaria atualização do memorygraphMCP"
    SKIP_MCP_INSTALL=true
  fi
fi

if [ "$SKIP_MCP_INSTALL" = false ] && ! command -v memorygraph &>/dev/null; then
  log_info "Instalando memorygraphMCP..."
  if [ "$INSTALLER" = "uv" ]; then
    run uv tool install memorygraphMCP
  else
    run pipx install memorygraphMCP
  fi

  if [ "$DRY_RUN" = false ]; then
    if command -v memorygraph &>/dev/null; then
      log_ok "memorygraphMCP instalado: $(memorygraph --version 2>/dev/null || echo '?')"
    else
      log_error "Instalação falhou. Tente: uv tool install memorygraphMCP"
      exit 1
    fi
  fi
fi

# ================================================================
# ETAPA 3: REGISTRAR MCP NO CLAUDE CODE
# ================================================================
log_section "Registrando MCP no Claude Code"

MCP_NAME="memorygraph"
MCP_REGISTERED=false

if [ "$DRY_RUN" = false ] && claude mcp list 2>/dev/null | grep -q "$MCP_NAME"; then
  log_ok "MCP '$MCP_NAME' já registrado"
  MCP_REGISTERED=true
fi

if [ "$MCP_REGISTERED" = false ]; then
  log_info "Registrando memorygraph no Claude Code (scope: user)..."
  run claude mcp add --scope user "$MCP_NAME" -- memorygraph --profile extended

  if [ "$DRY_RUN" = false ]; then
    if claude mcp list 2>/dev/null | grep -q "$MCP_NAME"; then
      log_ok "MCP registrado com sucesso"
    else
      log_warn "Registro pode ter falhado. Verifique: claude mcp list"
      WARNINGS=$((WARNINGS + 1))
    fi
  fi
fi

# ================================================================
# ETAPA 4: INSTALAR SKILLS E AGENTS
# ================================================================
log_section "Instalando Skills e Agents"

CLAUDE_SKILLS_DIR="$CLAUDE_HOME/skills"
CLAUDE_AGENTS_DIR="$CLAUDE_HOME/agents"

run mkdir -p "$CLAUDE_SKILLS_DIR" "$CLAUDE_AGENTS_DIR"

SKILL_COUNT=0
for skill_dir in "$SCRIPT_DIR/skills"/*/; do
  if [ -d "$skill_dir" ] && [ -f "$skill_dir/SKILL.md" ]; then
    skill_name="$(basename "$skill_dir")"
    dst="$CLAUDE_SKILLS_DIR/$skill_name"

    # Remove symlink antigo se existir
    if [ -L "$dst" ]; then
      run rm "$dst"
    elif [ -d "$dst" ] || [ -f "$dst" ]; then
      run mv "$dst" "${dst}.bak-$(date +%Y%m%d-%H%M%S)" 2>/dev/null || true
    fi

    run ln -sf "$skill_dir" "$dst"
    log_ok "Skill: $skill_name"
    SKILL_COUNT=$((SKILL_COUNT + 1))
  fi
done
log_info "Skills: $SKILL_COUNT instalada(s)"

AGENT_COUNT=0
for agent_file in "$SCRIPT_DIR/agents"/*.md; do
  if [ -f "$agent_file" ]; then
    agent_name="$(basename "$agent_file")"
    dst="$CLAUDE_AGENTS_DIR/$agent_name"

    if [ -L "$dst" ] || [ -f "$dst" ]; then
      run rm -f "$dst"
    fi

    run ln -sf "$agent_file" "$dst"
    log_ok "Agent: $agent_name"
    AGENT_COUNT=$((AGENT_COUNT + 1))
  fi
done
log_info "Agents: $AGENT_COUNT instalado(s)"

# ================================================================
# ETAPA 5: INSTALAR HOOKS AUTOMÁTICOS
# ================================================================
if [ "$INSTALL_HOOKS" = true ]; then
  log_section "Instalando Hooks Automáticos"

  CLAUDE_HOOKS_DIR="$CLAUDE_HOME/hooks"
  run mkdir -p "$CLAUDE_HOOKS_DIR"

  HOOK_FILE="$SCRIPT_DIR/hooks/memory_context_injector.py"

  if [ -f "$HOOK_FILE" ]; then
    run cp "$HOOK_FILE" "$CLAUDE_HOOKS_DIR/memory_context_injector.py"
    run chmod +x "$CLAUDE_HOOKS_DIR/memory_context_injector.py"
    log_ok "Hook instalado: memory_context_injector.py"
  else
    log_warn "Hook não encontrado: $HOOK_FILE"
    log_warn "O contexto automático não será injetado. Instale manualmente."
    WARNINGS=$((WARNINGS + 1))
  fi

  # Verificar se hook já está no settings.json
  SETTINGS_FILE="$CLAUDE_HOME/settings.json"
  if [ -f "$SETTINGS_FILE" ]; then
    if grep -q "memory_context_injector" "$SETTINGS_FILE"; then
      log_ok "Hook já registrado em settings.json"
    else
      log_warn "Hook NÃO está em settings.json"
      log_warn "Adicione manualmente em UserPromptSubmit hooks:"
      echo ""
      echo '    {"type": "command", "command": "python3 \"'"$CLAUDE_HOOKS_DIR/memory_context_injector.py\""'"}'
      echo ""
      WARNINGS=$((WARNINGS + 1))
    fi
  fi
else
  log_section "Hooks (pulados)"
  log_info "Use --no-hooks para instalar sem hooks automáticos (modo atual)"
fi

# ================================================================
# ETAPA 6: VERIFICAÇÃO FINAL
# ================================================================
log_section "Verificação Final"

CHECKS_OK=0
CHECKS_TOTAL=0

check() {
  local name="$1"
  local cmd="$2"
  CHECKS_TOTAL=$((CHECKS_TOTAL + 1))
  if [ "$DRY_RUN" = true ]; then
    log_dry "Verificaria: $name"
    CHECKS_OK=$((CHECKS_OK + 1))
  elif eval "$cmd" &>/dev/null 2>&1; then
    log_ok "$name"
    CHECKS_OK=$((CHECKS_OK + 1))
  else
    log_warn "Falhou: $name"
    WARNINGS=$((WARNINGS + 1))
  fi
}

check "Python 3.10+" "[ -n '$PYTHON_CMD' ] && command -v $PYTHON_CMD"
check "memorygraphMCP" "command -v memorygraph"
check "Claude CLI" "command -v claude"
check "Skills instaladas" "[ -d '$CLAUDE_SKILLS_DIR/memory-graph-suggester' ]"
check "Agents instalados" "[ -f '$CLAUDE_AGENTS_DIR/memory-orchestrator.md' ]"
check "Hook instalado" "[ -f '$CLAUDE_HOME/hooks/memory_context_injector.py' ]"

# ================================================================
# RESUMO FINAL
# ================================================================
echo ""
echo -e "${CYAN}${BOLD}════════════════════════════════════════════════╗"
echo "  INSTALAÇÃO CONCLUÍDA                           "
echo -e "════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "  Verificações: ${GREEN}${CHECKS_OK}/${CHECKS_TOTAL} OK${NC}"
[ "$WARNINGS" -gt 0 ] && echo -e "  Avisos:       ${YELLOW}${WARNINGS}${NC}"
[ "$ERRORS"   -gt 0 ] && echo -e "  Erros:        ${RED}${ERRORS}${NC}"
echo ""
echo -e "  ${BOLD}Próximos passos:${NC}"
echo "  1. Reinicie o Claude Code (obrigatório — carrega MCP e skills)"
echo "  2. Teste: claude mcp list | grep memorygraph"
echo "  3. Para bootstrap de um projeto: python3 mcp-server/bootstrap_project.py"
echo ""

if [ "$DRY_RUN" = true ]; then
  echo -e "  ${YELLOW}[DRY RUN] — nenhuma mudança foi aplicada${NC}"
  echo ""
fi

if [ "$ERRORS" -gt 0 ]; then
  exit 1
fi
