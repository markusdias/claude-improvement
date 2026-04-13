#!/bin/bash
# ============================================================
# claude-improvement: Install skills + agents into ~/.claude/
# ============================================================
# Instala (via symlink) todas as skills e agents do projeto
# no diretório global do Claude Code para que sejam descobertos
# e usados automaticamente.
#
# Uso:
#   ./scripts/install-to-claude.sh           # symlinks (recomendado)
#   ./scripts/install-to-claude.sh --copy    # copiar arquivos (independente)
#   ./scripts/install-to-claude.sh --dry-run # só mostra o que faria
#
# Desinstalar:
#   ./scripts/uninstall-from-claude.sh
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

CLAUDE_HOME="${CLAUDE_HOME:-$HOME/.claude}"
CLAUDE_SKILLS_DIR="$CLAUDE_HOME/skills"
CLAUDE_AGENTS_DIR="$CLAUDE_HOME/agents"

MODE="symlink"
DRY_RUN=false

for arg in "$@"; do
  case "$arg" in
    --copy) MODE="copy" ;;
    --dry-run) DRY_RUN=true ;;
    --help|-h)
      head -20 "$0"
      exit 0
      ;;
  esac
done

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info()  { echo -e "${BLUE}[INFO]${NC}  $1"; }
log_ok()    { echo -e "${GREEN}[OK]${NC}    $1"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC}  $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }
log_dry()   { echo -e "${YELLOW}[DRY]${NC}   $1"; }

echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║    claude-improvement: Install to ~/.claude/           ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""
log_info "Mode: $MODE"
log_info "Dry run: $DRY_RUN"
log_info "Claude home: $CLAUDE_HOME"
echo ""

# ============================================================
# Validar ambiente
# ============================================================
if [ ! -d "$CLAUDE_HOME" ]; then
  log_error "Claude home não encontrado: $CLAUDE_HOME"
  log_info "Instale Claude Code primeiro: https://claude.ai/code"
  exit 1
fi

mkdir -p "$CLAUDE_SKILLS_DIR" "$CLAUDE_AGENTS_DIR"

# ============================================================
# Função de instalação
# ============================================================
install_item() {
  local src="$1"
  local dst="$2"
  local name="$(basename "$src")"

  if [ -e "$dst" ]; then
    if [ -L "$dst" ]; then
      # Symlink existente — remover e recriar
      if [ "$DRY_RUN" = true ]; then
        log_dry "Remove symlink existente: $dst"
      else
        rm "$dst"
      fi
    elif [ -d "$dst" ] || [ -f "$dst" ]; then
      # Diretório/arquivo existente — backup
      local backup="${dst}.bak-$(date +%Y%m%d-%H%M%S)"
      if [ "$DRY_RUN" = true ]; then
        log_dry "Backup existente: $dst → $backup"
      else
        mv "$dst" "$backup"
        log_warn "Backup criado: $backup"
      fi
    fi
  fi

  if [ "$MODE" = "symlink" ]; then
    if [ "$DRY_RUN" = true ]; then
      log_dry "ln -sf $src $dst"
    else
      ln -sf "$src" "$dst"
      log_ok "Symlink: $name"
    fi
  else
    if [ "$DRY_RUN" = true ]; then
      log_dry "cp -r $src $dst"
    else
      cp -r "$src" "$dst"
      log_ok "Copiado: $name"
    fi
  fi
}

# ============================================================
# Instalar Skills
# ============================================================
echo ""
log_info "Instalando skills..."
echo ""

SKILL_COUNT=0
for skill_dir in "$PROJECT_DIR/skills"/*/; do
  if [ -d "$skill_dir" ]; then
    skill_name="$(basename "$skill_dir")"

    # Verificar se tem SKILL.md
    if [ ! -f "$skill_dir/SKILL.md" ]; then
      log_warn "Skill sem SKILL.md, pulando: $skill_name"
      continue
    fi

    install_item "$skill_dir" "$CLAUDE_SKILLS_DIR/$skill_name"
    SKILL_COUNT=$((SKILL_COUNT + 1))
  fi
done

log_info "Skills instaladas: $SKILL_COUNT"

# ============================================================
# Instalar Agents
# ============================================================
echo ""
log_info "Instalando agents..."
echo ""

AGENT_COUNT=0
for agent_file in "$PROJECT_DIR/agents"/*.md; do
  if [ -f "$agent_file" ]; then
    agent_name="$(basename "$agent_file")"

    install_item "$agent_file" "$CLAUDE_AGENTS_DIR/$agent_name"
    AGENT_COUNT=$((AGENT_COUNT + 1))
  fi
done

log_info "Agents instalados: $AGENT_COUNT"

# ============================================================
# Resumo Final
# ============================================================
echo ""
echo "╔════════════════════════════════════════════════════════╗"
echo "║                  INSTALAÇÃO COMPLETA                   ║"
echo "╠════════════════════════════════════════════════════════╣"
printf "║  Skills:    %-44s║\n" "$SKILL_COUNT instalada(s) em $CLAUDE_SKILLS_DIR"
printf "║  Agents:    %-44s║\n" "$AGENT_COUNT instalado(s) em $CLAUDE_AGENTS_DIR"
printf "║  Mode:      %-44s║\n" "$MODE"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

if [ "$DRY_RUN" = true ]; then
  log_warn "DRY RUN — nenhuma mudança foi aplicada"
  log_info "Execute sem --dry-run para instalar de verdade"
else
  log_ok "Skills e agents disponíveis globalmente no Claude Code"
  echo ""
  log_info "Próximos passos:"
  echo "  1. Reinicie Claude Code (se já estiver aberto)"
  echo "  2. As skills serão descobertas automaticamente"
  echo "  3. Teste: ./tests/run-all.sh"
  echo ""
  log_info "Para desinstalar:"
  echo "  ./scripts/uninstall-from-claude.sh"
fi
echo ""
