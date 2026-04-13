#!/bin/bash
# ============================================================
# claude-improvement: Restore Memory Database
# ============================================================
# Restaura um backup de memórias.
#
# Uso:
#   ./scripts/restore-memory.sh                              # último backup
#   ./scripts/restore-memory.sh -f backup-2026-04-13.json    # arquivo específico
#   ./scripts/restore-memory.sh -f ./backup.db --merge       # merge em vez de substituir
# ============================================================

BACKUP_FILE=""
BACKUP_DIR="$HOME/.memorygraph/backups"
MERGE=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    -f|--file) BACKUP_FILE="$2"; shift 2 ;;
    --merge) MERGE=true; shift ;;
    -h|--help)
      head -12 "$0"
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
echo -e "${BLUE}═══ Memory Restore ═══${NC}"
echo ""

# Auto-detect último backup se não especificado
if [ -z "$BACKUP_FILE" ]; then
  if [ -d "$BACKUP_DIR" ]; then
    BACKUP_FILE=$(ls -t "$BACKUP_DIR"/memory-backup-* 2>/dev/null | head -1)
  fi

  if [ -z "$BACKUP_FILE" ]; then
    echo -e "${RED}✗${NC} Nenhum backup encontrado em $BACKUP_DIR"
    echo "  Use: ./scripts/backup-memory.sh (primeiro)"
    echo "  Ou: ./scripts/restore-memory.sh -f /caminho/para/backup"
    exit 1
  fi

  echo "Último backup detectado: $BACKUP_FILE"
fi

# Resolver caminho (relativo ou absoluto)
if [ ! -f "$BACKUP_FILE" ] && [ -f "$BACKUP_DIR/$BACKUP_FILE" ]; then
  BACKUP_FILE="$BACKUP_DIR/$BACKUP_FILE"
fi

if [ ! -f "$BACKUP_FILE" ]; then
  echo -e "${RED}✗${NC} Backup não encontrado: $BACKUP_FILE"
  exit 1
fi

DB_PATH="${MEMORY_SQLITE_PATH:-$HOME/.memorygraph/memory.db}"
SIZE=$(du -h "$BACKUP_FILE" | cut -f1)

echo -e "${GREEN}✓${NC} Backup: $BACKUP_FILE ($SIZE)"
echo -e "${GREEN}✓${NC} Destino: $DB_PATH"
echo ""

# Backup do banco atual antes de substituir (safety net)
if [ -f "$DB_PATH" ] && [ "$MERGE" = false ]; then
  SAFETY_BACKUP="${DB_PATH}.before-restore-$(date +%Y%m%d-%H%M%S)"
  cp "$DB_PATH" "$SAFETY_BACKUP"
  echo -e "${YELLOW}ℹ${NC} Backup de segurança criado: $SAFETY_BACKUP"
fi

# Restaurar baseado no formato
case "$BACKUP_FILE" in
  *.json)
    if ! command -v memorygraph &>/dev/null; then
      echo -e "${RED}✗${NC} memorygraph não encontrado"
      exit 1
    fi

    echo "Importando via memorygraph import..."
    if [ "$MERGE" = true ]; then
      memorygraph import "$BACKUP_FILE" --merge 2>&1 || memorygraph import "$BACKUP_FILE" 2>&1
    else
      memorygraph import "$BACKUP_FILE" 2>&1
    fi
    ;;

  *.db|*.sqlite)
    if [ "$MERGE" = true ]; then
      echo -e "${YELLOW}⚠${NC} Merge não suportado para formato .db — usando replace"
    fi
    mkdir -p "$(dirname "$DB_PATH")"
    cp "$BACKUP_FILE" "$DB_PATH"
    echo -e "${GREEN}✓${NC} Banco restaurado"
    ;;

  *)
    echo -e "${RED}✗${NC} Formato desconhecido: $BACKUP_FILE"
    exit 1
    ;;
esac

echo ""
echo -e "${GREEN}✓${NC} Restore completo"
echo ""
echo "Verificar: memorygraph --health"
echo ""
