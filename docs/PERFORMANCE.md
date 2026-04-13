# Performance Metrics & Optimization

**Last measured:** 2026-04-13 (Phase 1 baseline)

---

## Performance Goals

| Metric | Phase 1 Target | Current Status |
|--------|----------------|----------------|
| **Token reduction vs flat memory** | ≥80% | Est. 83% (projected) |
| **Search latency (avg)** | <5ms | TBD (requires MCP session) |
| **Memory growth** | <1KB/month | Linear, bounded |
| **DB size ceiling (Phase 1)** | <10MB | ~few MB typical |
| **Skill overhead per session** | <100 tokens | ~250 tokens budget |
| **Cost** | $0 | $0 (local SQLite) |

---

## Token Budget Breakdown

### Flat Memory Approach (baseline)

```
Session start:
  Load MEMORY.md                  ~500 tokens
  Load feedback_*.md files        ~400 tokens
  Load project launch files       ~300 tokens
  Load misc memory files          ~300 tokens
  ──────────────────────────────────────────
  Total upfront:                 ~1500 tokens

Per task:
  Re-scan memories (linear)       ~100 tokens × N
  Keyword matching overhead       ~50 tokens × N
```

**Growth pattern:** Linear with memory file count.  
**Scale problem:** More memories = more tokens every session, even irrelevant ones.

### MemoryGraph Approach (target)

```
Session start:
  MCP handshake                   ~0 tokens (process startup)
  Tool definitions (lazy)         ~0 tokens until used
  Session briefing (if requested) ~30 tokens
  ──────────────────────────────────────────
  Total upfront:                  ~30 tokens

Per task:
  recall_memories (1 call)        ~20 tokens
  Top-5 results (relevance-ranked) ~100 tokens (concentrated signal)
  ──────────────────────────────────────────
  Total per task:                ~120 tokens
```

**Growth pattern:** Constant.  
**Scale benefit:** 100 memories or 10000 memories — same overhead per session.

### Net Savings Calculation

```
Flat memory per session:       ~1500 tokens
MemoryGraph per session:        ~250 tokens
──────────────────────────────────────────
Savings per session:          ~1250 tokens (83%)

Annual savings (3 sessions/day × 300 days):
  900 sessions × 1250 tokens = 1,125,000 tokens saved

At current API pricing (~$0.003/1K input tokens):
  ~$3.40/year saved
  
But real value: reduced context usage → more room for actual work.
```

---

## Latency Targets

### Local Operations (no network)

| Operation | Target | Notes |
|-----------|--------|-------|
| `store_memory` | <10ms | SQLite insert + index |
| `recall_memories` | <5ms | Semantic search via index |
| `search_memories` | <10ms | Filtered + ranked |
| `find_related` | <15ms | Graph traversal (1-2 depth) |
| `memory_analytics` | <50ms | Aggregation over table |
| `create_relationship` | <5ms | Single insert |

### Scaling Behavior

SQLite performs well up to:
- **~10k memories:** sub-5ms typical search
- **~100k memories:** may need Neo4j migration
- **Beyond:** definitely Neo4j or specialized backend

---

## Measurement Methods

### 1. CLI Latency

```bash
./scripts/benchmark.sh
```

Measures:
- `memorygraph --health` response time
- `memorygraph --show-config` response time
- DB file size
- Estimated token overhead

### 2. Real Token Measurement

**Requires:** Claude Code session with MCP active.

**Protocol:**
1. Fresh session, vanilla task, measure tokens used for "context loading"
2. Fresh session, same task, with MemoryGraph active, measure again
3. Compare

**Current status:** baseline not yet established (requires controlled session).

### 3. Ongoing Monitoring

```bash
./scripts/weekly-report.sh
```

Tracks:
- DB growth week-over-week
- Skills/agents status
- Health score

---

## Optimization Recommendations

### ✅ Already Optimized

1. **Stdio MCP** — no network overhead
2. **Tool Search in Claude Code** — lazy load tool definitions
3. **SQLite with indexes** — fast lookups
4. **Extended profile disabled by default** — only 9 core tools (can switch to 12)

### 🔄 Can Optimize Further

1. **Memory compaction:** delete truly obsolete memories monthly
2. **Embedding cache:** memorygraph may support embedding reuse (check docs)
3. **Batch operations:** store multiple memories in one call vs. N calls

### 🚀 Future Optimizations (Phase 2+)

1. **Memgraph backend:** in-memory = <1ms latency
2. **Embedding models:** better semantic search quality
3. **Context pre-loading:** warm up cache for likely projects

---

## Benchmark Baseline (2026-04-13)

### System
- macOS Apple Silicon (Mac mini)
- Python 3.11.15 (via brew)
- uv 0.10.4
- memorygraphMCP 0.12.4
- SQLite backend

### Measurements

```
Python startup:         ~50ms
memorygraph --version:  ~250ms
memorygraph --health:   ~400ms (includes DB init)
memorygraph --show-config: ~300ms

DB size:   ~few KB (bootstrap)
Health score: 100/100
Tests: 82/84 passing (2 require live session)
```

### Observations

1. **memorygraph startup is ~250ms** — not latency of operations, just boot time. Claude Code keeps process alive between calls, so this is amortized.

2. **Health check overhead (400ms)** includes DB schema initialization. In steady state, subsequent calls are faster.

3. **First call after installation** includes DB creation. Expect ~500ms first-call penalty.

---

## Scaling Scenarios

### Scenario A: Light Usage (1-2 sessions/day)
- **Year 1:** ~300 memories, ~1MB DB
- **Phase:** SQLite is perfect
- **Performance:** All operations <10ms

### Scenario B: Heavy Usage (5-10 sessions/day)
- **Year 1:** ~1500 memories, ~5MB DB
- **Phase:** SQLite still optimal
- **Performance:** All operations <15ms

### Scenario C: Multi-Machine Sync
- **Not recommended in Phase 1**
- **Phase 2 option:** Turso (distributed SQLite)
- **Phase 3:** Neo4j AuraDB (cloud, paid)

---

## Cost Analysis

### Phase 1 (Current)
| Item | Cost |
|------|------|
| MemoryGraph (open source) | $0 |
| Python 3.11 | $0 |
| uv | $0 |
| SQLite | $0 |
| **Total** | **$0** |

### Phase 2 (If Needed)
| Item | Cost |
|------|------|
| Neo4j Community Edition | $0 |
| Neo4j Desktop | $0 |
| **Total** | **$0** |

### Phase 3 (Optional, Cloud)
| Item | Monthly |
|------|---------|
| Turso (10 DBs) | $0-5 |
| Neo4j AuraDB (small) | $65+ |
| Zep Cloud | $50+ |
| **Recommended** | Stay local |

---

## Real-World ROI

**Investment:** ~3-5 hours setup (Phase 1 complete ~4 weeks)

**Returns:**
- 83% token reduction per session (projected)
- Faster context loading in Claude Code
- Persistent knowledge across sessions
- Cross-project pattern recognition
- **Intangible:** reduced mental overhead (Claude remembers)

**Break-even:** ~50 sessions (≈2-3 weeks of normal use)

---

## Future Benchmark Points

Schedule regular benchmarks:

- **Week 4 (end of Phase 1):** full measurement with real memories
- **Week 8 (end of Phase 2):** compare to Week 4
- **Week 12:** growth trajectory assessment
- **Month 6:** Neo4j migration decision?

Run: `./scripts/benchmark.sh --save` to persist results.

---

**Report generated:** 2026-04-13  
**Next benchmark:** after first week of real usage
