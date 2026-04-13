#!/bin/bash
# ============================================================
# claude-improvement: MemoryGraph MCP Setup Script
# ============================================================
# Instala e configura o MemoryGraph MCP para Claude Code.
#
# O MemoryGraph é um servidor MCP (stdio-based, não HTTP).
# Claude Code gerencia o processo automaticamente — não é
# necessário iniciar um servidor manualmente.
#
# Uso:
#   chmod +x install.sh
#   ./install.sh
#
# Com backend diferente (opcional):
#   MEMORY_BACKEND=neo4j ./install.sh
# ============================================================

set -e  # Parar em qualquer erro

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
BACKEND="${MEMORY_BACKEND:-sqlite}"
MCP_NAME="memorygraph"

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info()    { echo -e "${BLUE}[INFO]${NC}  $1"; }
log_ok()      { echo -e "${GREEN}[OK]${NC}    $1"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC}  $1"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $1"; }
log_section() { echo -e "\n${BLUE}===== $1 =====${NC}"; }

# ============================================================
# 1. VERIFICAR PRÉ-REQUISITOS
# ============================================================
log_section "Verificando pré-requisitos"

# Python 3.10+
if command -v python3 &>/dev/null; then
  PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
  PYTHON_MAJOR=$(python3 -c "import sys; print(sys.version_info.major)")
  PYTHON_MINOR=$(python3 -c "import sys; print(sys.version_info.minor)")

  if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 10 ]; then
    log_ok "Python $PYTHON_VERSION encontrado"
    PYTHON_CMD="python3"
  else
    log_warn "Python $PYTHON_VERSION encontrado, mas precisa de 3.10+"

    # Tentar python3.11 ou python3.12
    for py in python3.13 python3.12 python3.11 python3.10; do
      if command -v "$py" &>/dev/null; then
        log_ok "Encontrado $py"
        PYTHON_CMD="$py"
        break
      fi
    done

    if [ -z "$PYTHON_CMD" ]; then
      log_error "Python 3.10+ não encontrado."
      echo ""
      echo "Instale via Homebrew:"
      echo "  brew install python@3.11"
      echo ""
      echo "Ou via pyenv:"
      echo "  pyenv install 3.11"
      echo "  pyenv global 3.11"
      exit 1
    fi
  fi
else
  log_error "Python3 não encontrado. Instale via: brew install python@3.11"
  exit 1
fi

# uv (recomendado — instalado em /Users/marcus/.local/bin/uv)
if command -v uv &>/dev/null; then
  UV_VERSION=$(uv --version 2>/dev/null | head -1)
  log_ok "uv encontrado: $UV_VERSION"
  INSTALLER="uv"
elif command -v pipx &>/dev/null; then
  log_ok "pipx encontrado: $(pipx --version)"
  INSTALLER="pipx"
else
  log_warn "Nenhum instalador encontrado (uv ou pipx)."
  echo ""
  echo "Instalando pipx via pip..."
  $PYTHON_CMD -m pip install --user pipx
  $PYTHON_CMD -m pipx ensurepath
  export PATH="$PATH:$HOME/.local/bin"

  if command -v pipx &>/dev/null; then
    log_ok "pipx instalado"
    INSTALLER="pipx"
  else
    log_error "Falha ao instalar pipx. Tente manualmente:"
    echo "  brew install pipx"
    exit 1
  fi
fi

# Claude CLI
if ! command -v claude &>/dev/null; then
  log_error "Claude CLI não encontrado. Instale em: https://claude.ai/code"
  exit 1
fi
log_ok "Claude CLI encontrado: $(claude --version 2>/dev/null | head -1)"

# ============================================================
# 2. INSTALAR MEMORYGRAPHMCP
# ============================================================
log_section "Instalando MemoryGraph MCP"

# Verificar se já está instalado
if command -v memorygraph &>/dev/null; then
  INSTALLED_VERSION=$(memorygraph --version 2>/dev/null || echo "desconhecida")
  log_ok "memorygraph já instalado (versão $INSTALLED_VERSION)"

  read -p "Reinstalar/atualizar? [s/N] " -n 1 -r
  echo
  if [[ ! $REPLY =~ ^[Ss]$ ]]; then
    log_info "Pulando instalação"
    SKIP_INSTALL=true
  fi
fi

if [ "${SKIP_INSTALL:-false}" = "false" ]; then
  if [ "$INSTALLER" = "uv" ]; then
    log_info "Instalando com uv tool..."

    # Instalar com backend adequado
    if [ "$BACKEND" = "neo4j" ]; then
      uv tool install "memorygraphMCP[neo4j]"
    else
      uv tool install memorygraphMCP
    fi

  elif [ "$INSTALLER" = "pipx" ]; then
    log_info "Instalando com pipx..."

    if [ "$BACKEND" = "neo4j" ]; then
      pipx install "memorygraphMCP[neo4j]"
    else
      pipx install memorygraphMCP
    fi
  fi

  # Verificar instalação
  if command -v memorygraph &>/dev/null; then
    VERSION=$(memorygraph --version 2>/dev/null || echo "?")
    log_ok "memorygraphMCP instalado: $VERSION"
  else
    log_error "Instalação falhou. Tente manualmente:"
    echo "  uv tool install memorygraphMCP"
    echo "  # ou"
    echo "  pipx install memorygraphMCP"
    exit 1
  fi
fi

# ============================================================
# 3. VERIFICAR HEALTH
# ============================================================
log_section "Verificando MemoryGraph"

if memorygraph --health-json 2>/dev/null | grep -q '"status"'; then
  log_ok "memorygraph health check: OK"
else
  log_warn "Health check não retornou JSON (pode ser normal em versões antigas)"

  # Fallback: testar se o comando executa sem erro
  if memorygraph --help &>/dev/null; then
    log_ok "memorygraph responde ao --help (OK)"
  else
    log_warn "memorygraph parece ter problema. Verifique manualmente: memorygraph --health"
  fi
fi

# ============================================================
# 4. REGISTRAR NO CLAUDE CODE
# ============================================================
log_section "Registrando no Claude Code"

# Verificar se já está registrado
if claude mcp list 2>/dev/null | grep -q "$MCP_NAME"; then
  log_ok "MCP '$MCP_NAME' já registrado no Claude Code"

  read -p "Re-registrar (sobrescrever)? [s/N] " -n 1 -r
  echo
  if [[ $REPLY =~ ^[Ss]$ ]]; then
    claude mcp remove "$MCP_NAME" 2>/dev/null || true
    REGISTER=true
  else
    REGISTER=false
  fi
else
  REGISTER=true
fi

if [ "$REGISTER" = "true" ]; then
  if [ "$BACKEND" = "neo4j" ]; then
    log_info "Registrando com backend Neo4j..."
    log_warn "Certifique-se de ter as variáveis de ambiente configuradas:"
    echo "  MEMORY_NEO4J_URI=bolt://localhost:7687"
    echo "  MEMORY_NEO4J_USER=neo4j"
    echo "  MEMORY_NEO4J_PASSWORD=seu-password"
    echo ""

    claude mcp add --scope user "$MCP_NAME" \
      --env MEMORY_BACKEND=neo4j \
      --env MEMORY_NEO4J_URI="${MEMORY_NEO4J_URI:-bolt://localhost:7687}" \
      --env MEMORY_NEO4J_USER="${MEMORY_NEO4J_USER:-neo4j}" \
      --env MEMORY_NEO4J_PASSWORD="${MEMORY_NEO4J_PASSWORD:-}" \
      -- memorygraph --profile extended
  else
    log_info "Registrando com backend SQLite (padrão)..."
    claude mcp add --scope user "$MCP_NAME" -- memorygraph --profile extended
  fi

  # Verificar registro
  if claude mcp list 2>/dev/null | grep -q "$MCP_NAME"; then
    log_ok "MCP registrado com sucesso: $MCP_NAME"
  else
    log_error "Falha ao registrar MCP. Tente manualmente:"
    echo "  claude mcp add --scope user memorygraph -- memorygraph"
    exit 1
  fi
fi

# ============================================================
# 5. RESUMO FINAL
# ============================================================
log_section "Setup Completo"

echo ""
log_ok "MemoryGraph MCP instalado e configurado!"
echo ""
echo "  Backend:     $BACKEND"
echo "  Profile:     extended (12 tools)"
echo "  MCP Name:    $MCP_NAME"
echo "  Gerenciado:  Claude Code (automático)"
echo ""
echo "Próximos passos:"
echo "  1. Reinicie o Claude Code (para carregar o novo MCP)"
echo "  2. Teste: 'claude mcp list' — deve mostrar '$MCP_NAME: Connected'"
echo "  3. Verifique health: './health-check.sh'"
echo ""
echo "Documentação:"
echo "  https://github.com/memory-graph/memory-graph"
echo "  $PROJECT_DIR/docs/INSTALLATION.md"
echo ""
log_ok "Tudo pronto! Reinicie o Claude Code."
