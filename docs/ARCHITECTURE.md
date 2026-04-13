# Architecture Deep-Dive

**Project:** claude-improvement  
**Version:** Phase 1 (2026-04-13)  
**Owner:** Marcus Dias

---

## 1. System Overview

claude-improvement é um **sistema de memória semântica persistente** para Claude Code, composto por:

1. **Layer 1 — External Tool:** MemoryGraph MCP (Python, stdio-based)
2. **Layer 2 — Skills:** 3 skills composable (graph-suggester, semantic-search, audit-validator)
3. **Layer 3 — Agent:** memory-orchestrator (coordenação + decisões de uso)
4. **Layer 4 — Integration:** Scripts + installer para qualquer máquina/projeto

**Princípio fundamental:** Skills e agents são *delegadores*, não *executores*. Toda lógica de memória vive no servidor MCP externo (upgradável independentemente).

---

## 2. Architectural Layers

```
┌─────────────────────────────────────────────────────────┐
│  Layer 4 — Integration Scripts                          │
│  • install-to-claude.sh (symlinks to ~/.claude/)        │
│  • migrate-flat-memory.sh (imports existing memories)   │
│  • seed-memories.sh (bootstrap initial context)         │
│  • backup/restore (portable cross-machine)              │
└───────────────────────────┬─────────────────────────────┘
                            │ copies/links to
                            ▼
┌─────────────────────────────────────────────────────────┐
│  Layer 3 — Agent (Orchestrator)                         │
│  • memory-orchestrator                                  │
│    - Session start flow                                 │
│    - Task execution flow                                │
│    - Session end flow                                   │
│    - Token budget enforcement                           │
│    - Decision logic (when to store/search)              │
└───────────────────────────┬─────────────────────────────┘
                            │ coordinates
                            ▼
┌─────────────────────────────────────────────────────────┐
│  Layer 2 — Skills (Stateless operations)                │
│  • memory-graph-suggester (health + install)            │
│  • semantic-search-agent  (3 strategies + scoring)      │
│  • memory-audit-validator (health + cleanup)            │
└───────────────────────────┬─────────────────────────────┘
                            │ stdio MCP protocol
                            ▼
┌─────────────────────────────────────────────────────────┐
│  Layer 1 — External Tool (MemoryGraph MCP Server)       │
│  • Python package: memorygraphMCP 0.12.4                │
│  • Managed by Claude Code automatically                 │
│  • 12 tools (extended profile):                         │
│    store, recall, search, relate, analytics, etc.      │
└───────────────────────────┬─────────────────────────────┘
                            │ persists to
                            ▼
┌─────────────────────────────────────────────────────────┐
│  Layer 0 — Storage Backend                              │
│  • Phase 1: SQLite (~/.memorygraph/memory.db)           │
│  • Phase 2: Neo4j (when triggers fire)                  │
│  • Phase 3 (optional): Zep, FalkorDB, Turso             │
└─────────────────────────────────────────────────────────┘
```

---

## 3. Why MCP Stdio (Not HTTP)

**Discovery:** MemoryGraph is not an HTTP server. It's a stdio-based MCP server.

### Consequences

| Aspect | stdio MCP | Hypothetical HTTP |
|--------|-----------|-------------------|
| **Process management** | Claude Code spawns/manages | User must run server |
| **Port conflicts** | None | Yes |
| **Auth complexity** | None (local process) | Needed |
| **Latency** | Minimal (local IPC) | Network round-trip |
| **Setup** | `claude mcp add` | Manual start + port config |

### How Claude Code Manages It

When Claude Code starts:
1. Reads `~/.claude.json` (MCP registry)
2. For each registered MCP (e.g., `memorygraph`):
   - Spawns subprocess: `memorygraph --profile extended`
   - Opens bidirectional stdio pipe
   - Performs MCP handshake (`initialize` → `initialized`)
3. Tools are available on-demand via `tools/list` and `tools/call`

Claude Code **tool search** only loads tool definitions for tools being used — so having MCP registered doesn't add token overhead until a tool is invoked.

---

## 4. Skills Architecture

Skills are **stateless delegators**. They contain:

1. **Metadata (frontmatter):** name, description, version, tags
2. **Purpose:** what the skill does
3. **Instructions:** how Claude should use it
4. **Fallback behavior:** what happens when MCP is unavailable
5. **Troubleshooting:** common issues

Skills **do not contain** business logic or database operations — those live in the MCP server.

### Skill 1: memory-graph-suggester

**Role:** Gatekeeper — first point of contact

**Responsibilities:**
- Detect MCP status (`claude mcp list`)
- Suggest installation if missing
- Diagnose degraded state
- Report available tools when healthy

**Does NOT:**
- Install anything automatically
- Block tasks if MCP unavailable
- Store/retrieve memories directly

### Skill 2: semantic-search-agent

**Role:** Intelligent search

**Strategies:**
1. **Primary:** `recall_memories(query)` — semantic similarity
2. **Relationship:** `find_related(id, types)` — graph traversal
3. **Filtered:** `search_memories(query, filters)` — precise retrieval

**Scoring:**
- >0.85: use directly
- 0.60-0.85: verify date first
- 0.40-0.60: mention with caveat
- <0.40: ignore

**Temporal decay:**
- <30 days: full confidence
- 30-90 days: note age
- >90 days: verify currency
- >180 days: flag as potentially obsolete

### Skill 3: memory-audit-validator

**Role:** Graph health maintainer

**Phases:**
1. **Collect metrics:** `memory_analytics()`
2. **Detect problems:** obsolete, duplicate, isolated memories
3. **Generate report:** weekly audit document
4. **Execute actions:** only with user approval

**Hard rule:** Never delete without confirmation.

---

## 5. Agent Architecture

### memory-orchestrator

**Role:** Central decision-maker for memory operations

**Lifecycle:**

```
┌─────────────────────────────────────┐
│  SESSION START                      │
│  1. Health check (suggester skill)  │
│  2. Detect project from cwd         │
│  3. Load context (search skill)     │
│  4. Brief report                    │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  TASK EXECUTION (repeated)          │
│  1. Need context? → search skill    │
│  2. Execute task                    │
│  3. Worth storing? → store          │
│  4. Create relationships if needed  │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  SESSION END                        │
│  1. Consolidate learnings           │
│  2. Batch store new memories        │
│  3. Friday? → audit validator       │
└─────────────────────────────────────┘
```

### Token Budget

The orchestrator enforces a strict token budget per session:

| Operation | Est. tokens | Max per session |
|-----------|-------------|-----------------|
| Session briefing | 30 | 1× |
| Semantic search | 20 | 3× |
| Store memory | 15 | 5× |
| Create relationship | 10 | 8× |
| Audit report | 100 | 1× (weekly) |

**Total max: ~255 tokens/session** vs. ~1500 tokens for flat memory.

---

## 6. Data Model

### Memory

```json
{
  "id": "mem_abc123",
  "content": "Full text of the memory",
  "type": "solution",
  "metadata": {
    "project": "faqzap",
    "tags": ["whatsapp", "baileys", "session"],
    "source": "session-2026-04-13",
    "confidence": 0.9
  },
  "created_at": "2026-04-13T12:00:00Z",
  "updated_at": "2026-04-13T12:00:00Z"
}
```

**Types:** solution, learning, decision, context, pattern, warning

### Relationship

```json
{
  "id": "rel_xyz789",
  "source_id": "mem_abc123",
  "target_id": "mem_def456",
  "relationship_type": "solution",
  "metadata": {
    "confidence": 0.85
  }
}
```

**Types:** causal, solution, context, learning, similarity, workflow, quality

---

## 7. Storage Backend Strategy

### Phase 1: SQLite (current)

**Why:**
- Zero configuration
- Embedded (single file at `~/.memorygraph/memory.db`)
- Fast for <10k memories
- Full ACID

**Limits:**
- Single-writer (fine for single-user)
- No built-in replication

### Phase 2: Neo4j (on trigger)

**Trigger conditions:**
- Queries >100/day sustained
- Search latency >50ms
- Graph >10MB

**Migration:**
```bash
memorygraph export memories.json
# Change backend config
memorygraph import memories.json  # Now into Neo4j
```

**Zero skill changes** — abstracted by MCP protocol.

### Phase 3: Optional

- **Zep:** Temporal/bitemporal tracking
- **FalkorDB:** In-memory performance
- **Turso:** Distributed SQLite (sync across machines)

---

## 8. Fallback Behavior

The system **never blocks** user tasks if MCP is unavailable.

### Graceful Degradation Matrix

| MCP Status | Skills Behavior | User Experience |
|------------|-----------------|-----------------|
| **Connected** | Full semantic memory | Token-efficient context |
| **Degraded** | Warn + fallback to flat | Task completes, logged |
| **Not installed** | Suggest install + flat | Task completes + install hint |
| **Error** | Silent fallback + log | Task completes, warn at end |

---

## 9. Portability

### What Moves Between Machines

| Artifact | How to move |
|----------|-------------|
| **Code (skills/agents/scripts)** | `git clone https://github.com/markusdias/claude-improvement` |
| **Memory data** | `./scripts/backup-memory.sh` + `restore-memory.sh` |
| **MCP registration** | `./scripts/install-to-claude.sh` + manual `claude mcp add` |
| **Python/uv/memorygraph** | `./mcp-configs/install.sh` (runs pre-reqs check) |

### Complete Fresh-Install Sequence

```bash
# 1. Prerequisites
brew install python@3.11
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Clone project
git clone https://github.com/markusdias/claude-improvement
cd claude-improvement

# 3. Install MemoryGraph
./mcp-configs/install.sh

# 4. Install skills to Claude Code
./scripts/install-to-claude.sh

# 5. Seed initial memories
./scripts/seed-memories.sh

# 6. Verify
./scripts/status.sh
```

**Total time: ~10 minutes.**

---

## 10. Security Considerations

### Data Location
- SQLite DB at `~/.memorygraph/memory.db` (user-local)
- No cloud sync by default
- No telemetry

### Contents Sensitivity
Memories can contain:
- Project context (project names, tech stacks)
- Decisions and patterns
- **NOT recommended to store:** credentials, API keys, PII

Add to audit checklist: verify no sensitive data in memories.

### Backup Encryption
Backups are plaintext JSON/SQLite. For sensitive environments:
```bash
./scripts/backup-memory.sh -o /tmp/mem.json
gpg --encrypt --recipient marcus mem.json
```

---

## 11. Observability

### Metrics Available

| Metric | Source | Target |
|--------|--------|--------|
| Memory count | `memory_analytics()` | Track growth |
| Search latency | `memorygraph --health-json` | <5ms |
| DB size | `ls -lh ~/.memorygraph/memory.db` | <10MB (Phase 1) |
| MCP status | `claude mcp list` | Connected |
| Health score | `./scripts/status.sh` | ≥90/100 |

### Logs

- **memorygraph logs:** stderr (captured by Claude Code)
- **Script logs:** inline, no persistent log by default
- **Weekly reports:** `reports/week-YYYY-MM-DD.txt` (if `--save`)

---

## 12. Future Evolution (Phase 2+)

### Phase 2 (Week 5-8): Search Intelligence
- Cross-project pattern detection
- Automatic relationship inference
- Context-aware memory aging

### Phase 3 (Week 9-12): Deep Integration
- Hooks for automatic session context loading
- Project-specific memory namespaces
- Performance dashboards

### Phase 4 (Week 13+): Multi-Project Learning
- Share memories across machines (via Turso?)
- Cross-project pattern library
- Community memory templates

---

## Quick Reference

| Question | Answer |
|----------|--------|
| Where does memory live? | `~/.memorygraph/memory.db` (SQLite) |
| How do I add a memory? | `store_memory()` via MCP tools |
| How do I find a memory? | `recall_memories()` or `search_memories()` |
| How do I back up? | `./scripts/backup-memory.sh` |
| How do I move to new machine? | `git clone` + `install-to-claude.sh` + `restore-memory.sh` |
| What if MCP is down? | System falls back to flat memory (no task blocking) |
| How do I upgrade MemoryGraph? | `uv tool upgrade memorygraphMCP` (zero skill changes) |

---

**Last updated:** 2026-04-13
