#!/bin/bash
# ============================================================
# claude-improvement: Auto-Seed from Project Directories
# ============================================================
# Detecta projetos em /Volumes/HDextMacMini/projetos-DEV/
# e cria memórias de contexto básicas a partir de README.md,
# package.json, CLAUDE.md, etc.
#
# Uso:
#   ./scripts/seed-from-projects.sh                      # auto-detect
#   ./scripts/seed-from-projects.sh -d /path/to/projects
#   ./scripts/seed-from-projects.sh --dry-run
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

PROJECTS_DIR="/Volumes/HDextMacMini/projetos-DEV"
DRY_RUN=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    -d|--dir) PROJECTS_DIR="$2"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help)
      head -12 "$0"
      exit 0
      ;;
    *) shift ;;
  esac
done

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo ""
echo -e "${BLUE}═══ Seed from Projects ═══${NC}"
echo "Source: $PROJECTS_DIR"
echo ""

if [ ! -d "$PROJECTS_DIR" ]; then
  echo "✗ Diretório não encontrado: $PROJECTS_DIR"
  exit 1
fi

# Gerar JSON de contextos via Python
PYTHON_SCRIPT=$(mktemp -t seed-projects-XXXXXX.py)
trap "rm -f $PYTHON_SCRIPT" EXIT

cat > "$PYTHON_SCRIPT" <<'PYEOF'
#!/usr/bin/env python3
import json
import os
import sys
from datetime import datetime

projects_dir = sys.argv[1]
dry_run = sys.argv[2] == "true"

memories = []
found_projects = []

IGNORE = {".git", "node_modules", "dist", "build", ".next", ".cache",
          "__pycache__", ".venv", "venv", "claude-code-leak"}

def read_first_lines(path, n=10):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return "".join(f.readlines()[:n]).strip()
    except Exception:
        return ""

def detect_stack(project_path):
    """Detecta tecnologias a partir de arquivos presentes."""
    files = set()
    try:
        files = set(os.listdir(project_path))
    except Exception:
        return []

    tags = []
    if "package.json" in files:
        tags.append("nodejs")
        # Ler deps do package.json
        try:
            with open(os.path.join(project_path, "package.json")) as f:
                pkg = json.load(f)
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if "next" in deps: tags.append("nextjs")
            if "react" in deps: tags.append("react")
            if "@baileys" in " ".join(deps.keys()) or "baileys" in deps: tags.append("whatsapp")
            if "typescript" in deps: tags.append("typescript")
            if "prisma" in deps: tags.append("prisma")
        except Exception:
            pass

    if "pyproject.toml" in files or "requirements.txt" in files:
        tags.append("python")
    if "Cargo.toml" in files: tags.append("rust")
    if "go.mod" in files: tags.append("go")
    if "Dockerfile" in files: tags.append("docker")
    if "docker-compose.yml" in files: tags.append("docker-compose")
    if ".git" in files: tags.append("git")
    if "CLAUDE.md" in files: tags.append("claude-ready")

    return tags

def build_context_memory(project_name, project_path):
    """Constrói uma memória de contexto para o projeto."""
    tags = detect_stack(project_path)

    # Pegar descrição do README
    readme_path = None
    for name in ["README.md", "readme.md", "Readme.md"]:
        candidate = os.path.join(project_path, name)
        if os.path.exists(candidate):
            readme_path = candidate
            break

    description = f"Projeto em {project_path}"
    if readme_path:
        content = read_first_lines(readme_path, 5)
        # Primeiro parágrafo (ignorar headers)
        lines = [l.strip() for l in content.split("\n") if l.strip() and not l.startswith("#")]
        if lines:
            description = lines[0][:300]

    memory = {
        "content": f"{project_name}: {description}. Stack: {', '.join(tags) if tags else 'desconhecida'}. Localização: {project_path}",
        "type": "context",
        "metadata": {
            "project": project_name,
            "tags": tags[:8],
            "path": project_path,
            "source": "auto-seed-projects",
            "seeded_at": datetime.utcnow().isoformat() + "Z",
        }
    }
    return memory

# Escanear projetos
for entry in sorted(os.listdir(projects_dir)):
    if entry in IGNORE or entry.startswith("."):
        continue

    full_path = os.path.join(projects_dir, entry)
    if not os.path.isdir(full_path):
        continue

    memory = build_context_memory(entry, full_path)
    memories.append(memory)
    found_projects.append(entry)

# Output
result = {
    "version": "1.0",
    "source": "auto-seed-projects",
    "scanned": projects_dir,
    "count": len(memories),
    "memories": memories,
}

if dry_run:
    print(f"Encontrados {len(found_projects)} projetos:", file=sys.stderr)
    for p, m in zip(found_projects, memories):
        tags = ", ".join(m["metadata"]["tags"][:5]) or "—"
        print(f"  • {p}: [{tags}]", file=sys.stderr)
else:
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Geradas {len(memories)} memórias de contexto", file=sys.stderr)
PYEOF

if [ "$DRY_RUN" = true ]; then
  python3 "$PYTHON_SCRIPT" "$PROJECTS_DIR" "true"
  echo ""
  echo -e "${YELLOW}DRY RUN — nenhuma memória foi importada${NC}"
  exit 0
fi

OUTPUT_FILE=$(mktemp -t seed-projects-XXXXXX.json)
trap "rm -f $PYTHON_SCRIPT $OUTPUT_FILE" EXIT

python3 "$PYTHON_SCRIPT" "$PROJECTS_DIR" "false" > "$OUTPUT_FILE" 2>&1 >/dev/null

COUNT=$(python3 -c "import json; print(json.load(open('$OUTPUT_FILE'))['count'])" 2>/dev/null || echo "0")
echo "Gerado: $COUNT memórias de contexto"
echo ""

# Salvar cópia em examples/
PERSISTED="$PROJECT_DIR/examples/auto-seed-$(date +%Y-%m-%d).json"
cp "$OUTPUT_FILE" "$PERSISTED"
echo -e "${GREEN}✓${NC} Cópia salva em: $PERSISTED"
echo ""

# Tentar importar via memorygraph
if command -v memorygraph &>/dev/null; then
  echo "Importando no MemoryGraph..."
  if memorygraph import "$OUTPUT_FILE" 2>&1; then
    echo -e "${GREEN}✓${NC} Importação concluída"
  else
    echo -e "${YELLOW}⚠${NC} Import automático falhou — use o arquivo $PERSISTED manualmente"
  fi
fi

echo ""
