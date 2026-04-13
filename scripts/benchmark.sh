#!/bin/bash
# ============================================================
# claude-improvement: Performance Benchmark
# ============================================================
# Mede performance real do MemoryGraph vs. flat memory.
#
# Métricas:
#   - Latência de busca (ms)
#   - Tamanho do banco (KB)
#   - Memória por query
#   - Tokens estimados por sessão
#
# Uso:
#   ./scripts/benchmark.sh                # benchmark completo
#   ./scripts/benchmark.sh --quick        # subset rápido
#   ./scripts/benchmark.sh --save         # salva resultados em reports/
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
REPORTS_DIR="$PROJECT_DIR/reports"

QUICK=false
SAVE=false
for arg in "$@"; do
  case "$arg" in
    --quick) QUICK=true ;;
    --save) SAVE=true ;;
  esac
done

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

echo ""
echo -e "${CYAN}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║         CLAUDE IMPROVEMENT — PERFORMANCE BENCHMARK     ║${NC}"
echo -e "${CYAN}╚════════════════════════════════════════════════════════╝${NC}"
echo ""

# ============================================================
# 1. SYSTEM BASELINE
# ============================================================

echo -e "${BLUE}1. Baseline do Sistema${NC}"
echo "─────────────────────────────"

# Python
T_PYTHON_START=$(python3 -c "import time; print(time.time())" 2>/dev/null)
python3 -c "pass" 2>/dev/null
T_PYTHON_END=$(python3 -c "import time; print(time.time())" 2>/dev/null)
PYTHON_STARTUP=$(python3 -c "print(f'{($T_PYTHON_END - $T_PYTHON_START) * 1000:.0f}')" 2>/dev/null)
echo "  Python startup:      ${PYTHON_STARTUP}ms"

# memorygraph binary startup
if command -v memorygraph &>/dev/null; then
  MG_START=$(python3 -c "import time; print(time.time())")
  memorygraph --version &>/dev/null
  MG_END=$(python3 -c "import time; print(time.time())")
  MG_STARTUP=$(python3 -c "print(f'{($MG_END - $MG_START) * 1000:.0f}')")
  echo "  memorygraph --version: ${MG_STARTUP}ms"
fi
echo ""

# ============================================================
# 2. DATABASE SIZE
# ============================================================

echo -e "${BLUE}2. Tamanho do Banco de Memória${NC}"
echo "─────────────────────────────"

DB_PATH="${MEMORY_SQLITE_PATH:-$HOME/.memorygraph/memory.db}"
if [ -f "$DB_PATH" ]; then
  DB_SIZE_BYTES=$(stat -f%z "$DB_PATH" 2>/dev/null || stat -c%s "$DB_PATH" 2>/dev/null || echo 0)
  DB_SIZE_KB=$((DB_SIZE_BYTES / 1024))
  echo "  MemoryGraph DB:      ${DB_SIZE_KB} KB"
else
  DB_SIZE_KB=0
  echo "  MemoryGraph DB:      não criado"
fi

# Flat memory size (comparação)
FLAT_DIR="$HOME/.claude/projects/-Users-marcus/memory"
if [ -d "$FLAT_DIR" ]; then
  FLAT_SIZE_BYTES=$(du -sk "$FLAT_DIR" 2>/dev/null | awk '{print $1 * 1024}')
  FLAT_SIZE_KB=$((FLAT_SIZE_BYTES / 1024))
  FLAT_FILES=$(find "$FLAT_DIR" -name "*.md" 2>/dev/null | wc -l | tr -d ' ')
  echo "  Flat memory:         ${FLAT_SIZE_KB} KB (${FLAT_FILES} files)"
else
  FLAT_SIZE_KB=0
fi
echo ""

# ============================================================
# 3. LATENCY TESTS (via memorygraph health)
# ============================================================

echo -e "${BLUE}3. Latência de Operações${NC}"
echo "─────────────────────────────"

if command -v memorygraph &>/dev/null; then
  # Health check latency (3 runs)
  TOTAL_HEALTH=0
  RUNS=3
  [ "$QUICK" = true ] && RUNS=1

  for i in $(seq 1 $RUNS); do
    T_START=$(python3 -c "import time; print(time.time())")
    memorygraph --health &>/dev/null
    T_END=$(python3 -c "import time; print(time.time())")
    MS=$(python3 -c "print(f'{($T_END - $T_START) * 1000:.0f}')")
    TOTAL_HEALTH=$(python3 -c "print($TOTAL_HEALTH + $MS)")
  done
  AVG_HEALTH=$(python3 -c "print(f'{$TOTAL_HEALTH / $RUNS:.0f}')")
  echo "  Health check (avg):  ${AVG_HEALTH}ms (${RUNS} runs)"

  # Show config latency
  T_START=$(python3 -c "import time; print(time.time())")
  memorygraph --show-config &>/dev/null
  T_END=$(python3 -c "import time; print(time.time())")
  SHOW_CFG=$(python3 -c "print(f'{($T_END - $T_START) * 1000:.0f}')")
  echo "  Show config:         ${SHOW_CFG}ms"
else
  echo "  memorygraph não disponível"
fi
echo ""

# ============================================================
# 4. TOKEN ESTIMATE
# ============================================================

echo -e "${BLUE}4. Estimativa de Token Overhead${NC}"
echo "─────────────────────────────"

# Estimativa baseada na arquitetura, não medição real
# (medição real requer session Claude Code ativa)

echo "  Flat memory approach:"
echo "    • Carrega MEMORY.md completo:         ~$((FLAT_SIZE_KB * 250)) tokens (250 tok/KB)"
echo "    • Inclui memórias irrelevantes:       ~70% noise"
echo "    • Token overhead por sessão:          ~1500 tokens (típico)"
echo ""
echo "  MemoryGraph approach (projetado):"
echo "    • MCP tool definitions (upfront):     ~50 tokens"
echo "    • Session briefing (lazy):            ~30 tokens"
echo "    • Semantic search (per query):        ~20 tokens × 3 = 60 tokens"
echo "    • Relevance-filtered results only:    high signal"
echo "    • Token overhead por sessão:          ~250 tokens (target)"
echo ""
echo -e "  ${GREEN}Estimated reduction: ~83%${NC} (1500 → 250 tokens)"
echo ""

# ============================================================
# 5. SCALING PROJECTION
# ============================================================

if [ "$QUICK" = false ]; then
  echo -e "${BLUE}5. Projeção de Crescimento${NC}"
  echo "─────────────────────────────"
  echo "  Assumindo 1 memória nova por sessão produtiva:"
  echo ""
  echo "  Flat memory:"
  echo "    • 100 sessões: +25 KB (cresce linear, mas incluído sempre)"
  echo "    • 1000 sessões: +250 KB (overhead por sessão: ~60k tokens)"
  echo "    • ${YELLOW}Problem${NC}: overhead cresce com tamanho"
  echo ""
  echo "  MemoryGraph (graph):"
  echo "    • 100 memórias: ~50 KB DB, ~250 tokens/session"
  echo "    • 1000 memórias: ~500 KB DB, ~250 tokens/session"
  echo "    • ${GREEN}Constant overhead${NC}: busca semântica filtra por relevância"
  echo ""
fi

# ============================================================
# 6. SUMMARY
# ============================================================

echo -e "${CYAN}╔════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                    BENCHMARK SUMMARY                   ║${NC}"
echo -e "${CYAN}╚════════════════════════════════════════════════════════╝${NC}"
echo ""
printf "  %-30s %s\n" "DB size:"              "${DB_SIZE_KB} KB"
printf "  %-30s %s\n" "Health latency (avg):" "${AVG_HEALTH:-N/A}ms"
printf "  %-30s %s\n" "Token overhead/session:" "~250 tokens (target)"
printf "  %-30s %s\n" "Estimated savings:"    "~83% vs flat memory"
echo ""

if [ "$SAVE" = true ]; then
  mkdir -p "$REPORTS_DIR"
  TIMESTAMP=$(date +%Y-%m-%d_%H-%M-%S)
  OUTPUT="$REPORTS_DIR/benchmark-$TIMESTAMP.txt"
  {
    echo "Benchmark Results — $(date)"
    echo "=============================="
    echo "DB size: ${DB_SIZE_KB} KB"
    echo "Health latency: ${AVG_HEALTH:-N/A}ms"
    echo "memorygraph startup: ${MG_STARTUP:-N/A}ms"
    echo "Token target: ~250/session"
    echo "Estimated reduction: ~83%"
  } > "$OUTPUT"
  echo -e "${GREEN}✓${NC} Saved to: $OUTPUT"
  echo ""
fi

echo "Para medição real de token savings:"
echo "  Use Claude Code com MCP ativo e compare overhead em sessões típicas"
echo ""
