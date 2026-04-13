#!/bin/bash
# ============================================================
# claude-improvement: Seed Initial Memories
# ============================================================
# Popula o MemoryGraph com memórias base dos projetos conhecidos.
# Lê ./examples/seed-memories.json e importa.
#
# Uso:
#   ./scripts/seed-memories.sh
#   ./scripts/seed-memories.sh --dry-run
#   ./scripts/seed-memories.sh -f custom-seeds.json
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

SEED_FILE="$PROJECT_DIR/examples/seed-memories.json"
DRY_RUN=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    -f|--file) SEED_FILE="$2"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help)
      head -11 "$0"
      exit 0
      ;;
    *) shift ;;
  esac
done

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo ""
echo -e "${BLUE}═══ Seed Memories ═══${NC}"
echo ""

if [ ! -f "$SEED_FILE" ]; then
  echo -e "${RED}✗${NC} Seed file não encontrado: $SEED_FILE"
  exit 1
fi

if ! command -v memorygraph &>/dev/null; then
  echo -e "${RED}✗${NC} memorygraph não instalado"
  echo "  Execute: ./mcp-configs/install.sh"
  exit 1
fi

# Contar memórias
COUNT=$(python3 -c "import json; print(len(json.load(open('$SEED_FILE')).get('memories', [])))" 2>/dev/null || echo "?")

echo "Seed file: $SEED_FILE"
echo "Memórias: $COUNT"
echo ""

if [ "$DRY_RUN" = true ]; then
  echo -e "${YELLOW}DRY RUN — listando memórias sem importar:${NC}"
  python3 -c "
import json
data = json.load(open('$SEED_FILE'))
for m in data.get('memories', []):
    name = m.get('metadata', {}).get('project', 'global')
    type_ = m.get('type', 'context')
    preview = m['content'][:80] + ('...' if len(m['content']) > 80 else '')
    print(f'  • [{type_:10}] [{name:15}] {preview}')
" 2>/dev/null
  exit 0
fi

# Importar
echo "Importando..."
if memorygraph import "$SEED_FILE" 2>&1; then
  echo -e "${GREEN}✓${NC} Seed memories importadas com sucesso"
  echo ""
  echo "Próximos passos:"
  echo "  1. Testar busca: use recall_memories('faqzap') no Claude Code"
  echo "  2. Verificar total: use memory_analytics()"
else
  echo -e "${YELLOW}⚠${NC} Import via CLI falhou (pode ser normal em versões antigas)"
  echo ""
  echo "Alternativa: use Claude Code para importar manualmente:"
  echo "  from $SEED_FILE — parse e use store_memory() em batch"
fi

echo ""
