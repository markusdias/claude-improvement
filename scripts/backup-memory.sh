#!/bin/bash
# ============================================================
# claude-improvement: Backup Memory Database
# ============================================================
# Exporta o banco de memórias para um arquivo portátil.
# Suporta formatos: sqlite (direct copy) ou json (via memorygraph export).
#
# Uso:
#   ./scripts/backup-memory.sh                    # json em ~/.memorygraph/backups/
#   ./scripts/backup-memory.sh -o ~/Desktop       # destino custom
#   ./scripts/backup-memory.sh -f sqlite          # cópia direta do .db
# ============================================================

FORMAT="json"
OUTPUT_DIR="$HOME/.memorygraph/backups"

while [[ $# -gt 0 ]]; do
  case "$1" in
    -f|--format) FORMAT="$2"; shift 2 ;;
    -o|--output) OUTPUT_DIR="$2"; shift 2 ;;
    -h|--help)
      head -15 "$0"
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

mkdir -p "$OUTPUT_DIR"

TIMESTAMP=$(date +%Y-%m-%d_%H-%M-%S)
DB_PATH="${MEMORY_SQLITE_PATH:-$HOME/.memorygraph/memory.db}"

echo ""
echo -e "${BLUE}═══ Memory Backup ═══${NC}"
echo ""

if [ ! -f "$DB_PATH" ]; then
  echo -e "${RED}✗${NC} Banco não encontrado: $DB_PATH"
  echo "  Nada para fazer backup."
  exit 1
fi

DB_SIZE=$(du -h "$DB_PATH" | cut -f1)
echo -e "${GREEN}✓${NC} Banco encontrado: $DB_PATH ($DB_SIZE)"

case "$FORMAT" in
  json)
    BACKUP_FILE="$OUTPUT_DIR/memory-backup-$TIMESTAMP.json"

    if ! command -v memorygraph &>/dev/null; then
      echo -e "${RED}✗${NC} memorygraph não encontrado — use --format sqlite"
      exit 1
    fi

    echo "Exportando via memorygraph export..."
    if memorygraph export "$BACKUP_FILE" 2>&1; then
      SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
      echo -e "${GREEN}✓${NC} Backup salvo: $BACKUP_FILE ($SIZE)"
    else
      echo -e "${YELLOW}⚠${NC} Export falhou, usando cópia direta..."
      cp "$DB_PATH" "$OUTPUT_DIR/memory-backup-$TIMESTAMP.db"
      echo -e "${GREEN}✓${NC} Backup salvo: $OUTPUT_DIR/memory-backup-$TIMESTAMP.db"
    fi
    ;;

  sqlite|db)
    BACKUP_FILE="$OUTPUT_DIR/memory-backup-$TIMESTAMP.db"
    cp "$DB_PATH" "$BACKUP_FILE"
    SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo -e "${GREEN}✓${NC} Backup salvo: $BACKUP_FILE ($SIZE)"
    ;;

  *)
    echo -e "${RED}✗${NC} Formato inválido: $FORMAT (use json ou sqlite)"
    exit 1
    ;;
esac

echo ""
echo -e "${BLUE}Backups disponíveis em $OUTPUT_DIR:${NC}"
ls -lhrt "$OUTPUT_DIR" 2>/dev/null | tail -10 | awk '{print "  " $9 "  (" $5 ")"}' | grep -v "^  $"

echo ""
echo "Para restaurar: ./scripts/restore-memory.sh -f $(basename $BACKUP_FILE)"
echo ""
