#!/bin/bash
# ============================================================
# claude-improvement: Migrate Flat Memory to MemoryGraph
# ============================================================
# Importa memórias existentes em ~/.claude/projects/*/memory/*.md
# para o MemoryGraph, preservando estrutura e metadados.
#
# Estratégia:
#   1. Ler cada arquivo .md em ~/.claude/projects/*/memory/
#   2. Parse do frontmatter (name, description, type)
#   3. Criar memory JSON compatível com memorygraph import
#   4. Executar import em lote
#
# Uso:
#   ./scripts/migrate-flat-memory.sh               # migra tudo
#   ./scripts/migrate-flat-memory.sh --dry-run     # só mostra o que faria
#   ./scripts/migrate-flat-memory.sh -s SOURCE     # source custom
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

SOURCE_DIR="$HOME/.claude/projects/-Users-marcus/memory"
DRY_RUN=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    -s|--source) SOURCE_DIR="$2"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help)
      head -20 "$0"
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
echo -e "${BLUE}═══ Migrate Flat Memory to MemoryGraph ═══${NC}"
echo ""
echo "Source: $SOURCE_DIR"
echo "Dry run: $DRY_RUN"
echo ""

if [ ! -d "$SOURCE_DIR" ]; then
  echo -e "${RED}✗${NC} Source não encontrado: $SOURCE_DIR"
  exit 1
fi

# Check memorygraph
if ! command -v memorygraph &>/dev/null; then
  echo -e "${RED}✗${NC} memorygraph não instalado"
  echo "  Execute primeiro: ./mcp-configs/install.sh"
  exit 1
fi

# Delegar parsing para Python (mais confiável que bash puro)
MIGRATE_SCRIPT=$(mktemp -t migrate-XXXXXX.py)
trap "rm -f $MIGRATE_SCRIPT" EXIT

cat > "$MIGRATE_SCRIPT" <<'PYEOF'
#!/usr/bin/env python3
"""
Migrate flat memory markdown files to MemoryGraph JSON format.
Reads SOURCE_DIR and outputs JSON to stdout for memorygraph import.
"""
import os
import sys
import re
import json
import hashlib
from datetime import datetime
from pathlib import Path

source_dir = sys.argv[1]
dry_run = sys.argv[2] == "true"

def parse_frontmatter(content):
    """Extrai frontmatter YAML simples (name, description, type, etc)."""
    fm = {}
    body = content

    if content.startswith("---"):
        end = content.find("---", 3)
        if end != -1:
            fm_text = content[3:end].strip()
            body = content[end+3:].strip()

            for line in fm_text.split("\n"):
                if ":" in line:
                    key, _, value = line.partition(":")
                    fm[key.strip()] = value.strip()

    return fm, body

def infer_type(name, content):
    """Inferir tipo de memória a partir do nome/conteúdo."""
    name_lower = name.lower()
    content_lower = content.lower()

    if "feedback" in name_lower or "rule" in name_lower:
        return "learning"
    if "project" in name_lower or "launch" in name_lower:
        return "context"
    if "decision" in name_lower or "adr" in name_lower:
        return "decision"
    if "bug" in name_lower or "fix" in name_lower:
        return "solution"
    if "warning" in name_lower or "avoid" in name_lower:
        return "warning"
    if "pattern" in name_lower:
        return "pattern"

    return "context"  # default

def extract_tags(name, content):
    """Extrair tags relevantes."""
    tags = set()

    # Tags do nome do arquivo
    for word in re.findall(r"[a-zA-Z]+", name):
        if len(word) > 3 and word.lower() not in ["memory", "file", "markdown"]:
            tags.add(word.lower())

    # Palavras-chave comuns
    keywords = ["design", "skill", "agent", "mcp", "memory", "faqzap", "orchai",
                "hermes", "baileys", "whatsapp", "python", "node", "typescript",
                "docker", "github", "git", "claude"]
    for kw in keywords:
        if kw in content.lower():
            tags.add(kw)

    return list(tags)[:8]  # máximo 8 tags

def generate_id(path, content):
    """Gerar ID determinístico a partir do path + primeiros 100 chars."""
    hash_input = f"{path}:{content[:100]}"
    return hashlib.md5(hash_input.encode()).hexdigest()[:12]

def migrate_file(file_path):
    """Processar um arquivo e retornar memory object."""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    if not content.strip():
        return None

    rel_path = os.path.relpath(file_path, source_dir)
    name = os.path.splitext(os.path.basename(file_path))[0]

    fm, body = parse_frontmatter(content)

    memory = {
        "id": generate_id(rel_path, content),
        "content": body.strip() if body else content.strip(),
        "type": fm.get("type", infer_type(name, content)),
        "metadata": {
            "source": "flat-memory-migration",
            "source_file": rel_path,
            "name": fm.get("name", name),
            "description": fm.get("description", ""),
            "tags": extract_tags(name, content),
            "migrated_at": datetime.utcnow().isoformat() + "Z",
        },
        "created_at": datetime.utcnow().isoformat() + "Z",
    }

    return memory

# Processar arquivos
memories = []
skipped = []

for root, _, files in os.walk(source_dir):
    for fname in files:
        if not fname.endswith(".md"):
            continue

        file_path = os.path.join(root, fname)

        # Pular MEMORY.md (é o índice, não uma memória individual)
        if fname == "MEMORY.md":
            skipped.append(file_path)
            continue

        try:
            memory = migrate_file(file_path)
            if memory:
                memories.append(memory)
        except Exception as e:
            print(f"ERROR parsing {file_path}: {e}", file=sys.stderr)
            skipped.append(file_path)

# Output
output = {
    "version": "1.0",
    "exported_at": datetime.utcnow().isoformat() + "Z",
    "source": "flat-memory-migration",
    "count": len(memories),
    "memories": memories,
}

if dry_run:
    print(f"Would migrate: {len(memories)} memories", file=sys.stderr)
    print(f"Skipped: {len(skipped)} files", file=sys.stderr)
    for m in memories:
        print(f"  • {m['metadata']['name']} ({m['type']}) — {len(m['content'])} chars",
              file=sys.stderr)
else:
    print(json.dumps(output, indent=2, ensure_ascii=False))
    print(f"Migrated: {len(memories)} memories", file=sys.stderr)
    print(f"Skipped: {len(skipped)} files", file=sys.stderr)
PYEOF

chmod +x "$MIGRATE_SCRIPT"

if [ "$DRY_RUN" = true ]; then
  python3 "$MIGRATE_SCRIPT" "$SOURCE_DIR" "true"
  echo ""
  echo -e "${YELLOW}DRY RUN — nenhuma memória foi importada${NC}"
  exit 0
fi

# Gerar JSON de migração
OUTPUT_FILE=$(mktemp -t migrate-XXXXXX.json)
trap "rm -f $MIGRATE_SCRIPT $OUTPUT_FILE" EXIT

if ! python3 "$MIGRATE_SCRIPT" "$SOURCE_DIR" "false" > "$OUTPUT_FILE" 2>/tmp/migrate-errors; then
  echo -e "${RED}✗${NC} Erro no parse:"
  cat /tmp/migrate-errors
  exit 1
fi

cat /tmp/migrate-errors >&2

COUNT=$(python3 -c "import json; print(json.load(open('$OUTPUT_FILE'))['count'])" 2>/dev/null || echo "?")
echo ""
echo -e "${GREEN}✓${NC} $COUNT memórias preparadas"
echo ""

# Import via memorygraph
echo "Importando no MemoryGraph..."
if memorygraph import "$OUTPUT_FILE" 2>&1; then
  echo -e "${GREEN}✓${NC} Importação concluída"
else
  echo -e "${YELLOW}⚠${NC} Import via CLI falhou, arquivo JSON salvo em:"
  PERSISTED="$HOME/.memorygraph/migration-$(date +%Y%m%d-%H%M%S).json"
  cp "$OUTPUT_FILE" "$PERSISTED"
  echo "    $PERSISTED"
  echo ""
  echo "Importe manualmente ou via session Claude Code usando o arquivo JSON."
fi

echo ""
