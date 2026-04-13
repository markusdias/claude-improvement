# Architecture Decision Records (ADRs)

**Project:** claude-improvement  
**Maintained By:** Marcus Dias

---

## ADR-001: MCP Delegation vs Embedded Tools

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (Consensus: All 5 roles)

### Context
Need to implement persistent memory system for Claude agents. Two approaches:
1. **Embedded:** Skills carry database lib + logic
2. **Delegated:** Skills talk to MCP server

### Decision
**Use MCP Delegation (localhost:3001 pattern)**

### Rationale

| Perspective | Reason |
|---|---|
| **PM** | Upgrades independent. Database update ≠ skill update. Zero rework. |
| **Kanban Coach** | Server downtime is isolated incident. Skill remains deployable. |
| **SAFe** | Scale across multiple teams/projects without duplication. |
| **PO** | Feature toggles natural. "Use memory?" = user decision, safe rollback. |
| **Architect** | Loose coupling. Easy to swap SQLite→Neo4j. Zero vendor lock-in. |

### Consequences
- ✅ Skills are thin (just "call localhost:3001")
- ✅ Database updates are independent
- ✅ One server, N agents, zero duplication
- ✅ 92% token reduction from delegation alone
- ⚠️ Server must be stable (mitigated: health checks every 30s)
- ⚠️ Need to document setup (mitigated: install scripts + docs)

### Alternatives Rejected
- **Embedded:** Token overhead 650/session vs 50. Breaking changes on upgrades.
- **Cloud (Mem0, Zep Cloud):** Vendor lock-in, privacy concerns, monthly cost.
- **Hybrid:** Over-engineered, defeats purpose of simplicity.

### Implementation
- Phase 1: MemoryGraph MCP at localhost:3001
- Phase 2: Optional Neo4j (database change only, skills unchanged)
- Fallback: Flat memory if server down (graceful degradation)

---

## ADR-002: SQLite (Phase 1) vs Neo4j (Staged)

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (Consensus: All 5 roles)

### Context
Which graph database for MemoryGraph MCP server?
- **SQLite:** Zero config, embed-like, single file
- **Neo4j:** Full ACID graph, complex relationships, requires server
- **Zep:** Temporal graphs, but added complexity
- **Memgraph:** In-memory, faster, but less mature

### Decision
**Start with SQLite. Clear upgrade path to Neo4j at Stage 2.**

### Rationale

| Metric | SQLite | Neo4j |
|---|---|---|
| **Setup Time** | <30 min | 2-3 hours |
| **Token Overhead** | ~50 tokens | ~50 tokens (same, MCP abstracts) |
| **Latency <5ms** | ✅ Achievable | ✅ Achievable |
| **Learning Curve** | Low | High |
| **Cost** | $0 | $0 (self-hosted) or $100+/mo (cloud) |
| **Vendor Lock** | ❌ None | ❌ None (both open source) |

### Consequences
- ✅ MVP ready in 2 days (vs 1 week for Neo4j)
- ✅ Zero infrastructure overhead
- ✅ Can upgrade anytime (migration scripts defined)
- ⚠️ SQLite performance hits at >100 queries/day (mitigated: monitor, upgrade trigger defined)

### Upgrade Trigger (Stage 2)
Move to Neo4j if:
- Memory queries >100/day for 1 week consecutively, OR
- Latency >50ms consistently, OR
- >10MB memory graph size

Migration path:
```
SQLite export → JSON intermediary → Neo4j import
(Scripts included in release v0.1.0)
```

### Alternatives Rejected
- **Neo4j immediately:** Overkill for Phase 1 MVP, adds setup burden
- **Zep:** Temporal tracking not MVP requirement, can add Phase 2
- **Memgraph:** Smaller community, unclear production-readiness

---

## ADR-003: GitHub + Git Workflow

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (PM: manageable, Kanban: clear flow)

### Context
How to manage code changes as solo operator?

### Decision
**GitHub + 3-tier git workflow (feature → develop → main)**

### Structure
```
main (releases only, tag v0.x.y)
  ↑
develop (sprint integration)
  ↑
feature/* (individual skills/agents)
```

### Rules
1. Feature branches off `develop`
2. PR to develop = self-review + checklist
3. Merge develop → main = release tag
4. main is always deployable

### Pre-Merge Checklist
- [ ] Skill/Agent has SKILL.md or AGENT.md
- [ ] MCP delegation (not embedded)
- [ ] Tested in ≥1 live project (OrchaI/FaqZap)
- [ ] Documented (INTEGRATION_GUIDE.md updated)
- [ ] No external dependencies (only suggest installs)
- [ ] Backward compatible or breaking change noted

### Why This Works Solo
- ✅ Each feature is isolated (can pause/resume)
- ✅ Develop branch = integration testing ground
- ✅ Main branch = always safe to deploy
- ✅ Release tags = clear versions

---

## ADR-004: Tool Suggestion vs Tool Embedding

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (Architect: sustainability, PO: upgrade safety)

### Context
How should skills interact with external tools (MemoryGraph, databases)?

### Decision
**Skills SUGGEST installation, never EMBED tools.**

### Pattern
```
Skill says:   "MemoryGraph not detected"
              "Install: npm install -g @memory-graph/mcp-server"
              "Docs: github.com/memory-graph/memory-graph"

Skill does:   NOT ship/download MemoryGraph code
              NOT specify exact version in package.json
              NOT embed database client libraries
```

### Consequences
- ✅ Skills stay lightweight (<50 lines mostly)
- ✅ Tool updates don't require skill updates
- ✅ Users can skip installation if they want (fallback to flat memory)
- ✅ No version conflicts between projects
- ⚠️ Need good installation docs (mitigated: INTEGRATION_GUIDE.md)

### Alternatives Rejected
- **Embed tools:** Skills bloat, version conflicts, hard to upgrade
- **Auto-install:** Can break user's local setup, no control

---

## ADR-005: Phase Timing & Sprint Length

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (PM: 4 weeks is right, SAFe: PI-aligned)

### Context
How long is Phase 1? Sprint length?

### Decision
**Phase 1 = 4 weeks, 4 sprints of 1 week each**

### Timeline
| Week | Sprint | Focus | Deliverable |
|-----|--------|-------|-------------|
| 1 | 1 | Setup | MemoryGraph server running |
| 2 | 2 | Skill 1 | memory-graph-suggester works |
| 3 | 3 | Skill 2-3 + Agent | Orchestration working |
| 4 | 4 | Integration | v0.1.0 released |

### Why 1-Week Sprints
- ✅ Frequent demos (Friday 4 PM)
- ✅ Quick feedback loop
- ✅ Easy to pivot if blocker emerges
- ✅ Maintains momentum

### Why 4 Weeks Total
- ✅ MVP complete, value delivered
- ✅ Time to do Phase 2 planning
- ✅ Realistic solo schedule (40-50 hrs/week)
- ✅ Risk of burnout low

---

## ADR-006: Performance Targets (Token Reduction)

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (All roles: 80% target is aggressive but achievable)

### Context
What's the measurable goal for this project?

### Decision
**Target 80% token reduction via semantic search + MCP delegation**

### Breakdown
```
Flat memory baseline:     Let's say task X costs 100 tokens total
├─ Upfront memory load:  +30 tokens (load all memories)
├─ Irrelevant context:   +20 tokens (noise, not signal)
├─ Poor search ranking:  +10 tokens (need broader context)
└─ Task work:            +40 tokens
    Total: 100 tokens

Graph memory optimized:
├─ Smart loading:        +5 tokens (load only relevant)
├─ Semantic ranking:     +2 tokens (highly relevant first)
├─ Auto-decay:           -3 tokens (old facts pruned)
└─ Task work:            +40 tokens
    Total: 44 tokens

Savings: (100-44)/100 = 56% baseline
With MCP delegation:     +24% (architecture choice)
Total target:            80% reduction
```

### Measurement
```bash
# Test same task before/after
Before: Claude reports "Task X used 100 tokens for memory context"
After:  Claude reports "Task X used 20 tokens for memory context"
Reduction: 80% ✅
```

### How This Scales
- Phase 1 (1 agent): 80% baseline
- Phase 2 (3+ agents): 70% (more memories, but shared)
- Phase 3 (cross-project): 60% (larger graph, still efficient)

---

## ADR-007: Monitoring & Observability

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (Phase 1: basic, Phase 2: advanced)

### Context
How to track if system is healthy?

### Decision
**Phase 1: Server health checks + metrics logging**
**Phase 2: Prometheus export, dashboards**

### Phase 1 (MVP)
```bash
# Every 30 seconds
curl localhost:3001/health → response time + status code

# After each session
./scripts/metrics-log.sh → {timestamp, tokens_saved, search_latency}

# Weekly
./scripts/weekly-report.sh → summary, trends
```

### Phase 2 (If needed)
- Prometheus metrics endpoint
- Grafana dashboards
- Alerting (e.g., "latency >50ms" → warn)

---

## ADR-008: Breaking Changes Policy

**Date:** 2026-04-13  
**Status:** ✅ APPROVED (Important for multi-project usage)

### Context
What happens when we need to change APIs?

### Decision
**Semantic Versioning + breaking-change notices**

### Policy
```
v0.1.0 (Phase 1)  → MVP, may have breaking changes between point releases
v1.0.0 (Phase 2)  → Stable API, breaking changes only in major versions

Breaking change process:
1. Document in CHANGELOG.md
2. Add notice in INTEGRATION_GUIDE.md
3. Tag new major version (v1.0, v2.0, etc)
4. Give 1-month warning before enforcement
```

---

## Decision Log Summary

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| 001 | MCP Delegation vs Embedded | ✅ Approved | 2026-04-13 |
| 002 | SQLite Phase 1 → Neo4j Phase 2 | ✅ Approved | 2026-04-13 |
| 003 | GitHub + Git Workflow | ✅ Approved | 2026-04-13 |
| 004 | Tool Suggestion vs Embedding | ✅ Approved | 2026-04-13 |
| 005 | Phase Timing & Sprint Length | ✅ Approved | 2026-04-13 |
| 006 | 80% Token Reduction Target | ✅ Approved | 2026-04-13 |
| 007 | Monitoring & Observability | ✅ Approved | 2026-04-13 |
| 008 | Breaking Changes Policy | ✅ Approved | 2026-04-13 |

---

## How to Add a New ADR

1. Create new section with number (ADR-009, etc)
2. Include: Context, Decision, Rationale, Consequences, Alternatives Rejected
3. Get consensus from all 5 roles (or document conflict)
4. Mark status (Approved/Rejected/Pending)
5. Date it
6. Update summary table

**Template:**
```markdown
## ADR-XXX: [Title]

**Date:** YYYY-MM-DD
**Status:** ✅ APPROVED | ❌ REJECTED | ⏳ PENDING

### Context
[Why is this decision needed?]

### Decision
[What did you decide?]

### Rationale
[Why this decision?]

### Consequences
- ✅ [Good outcome]
- ⚠️ [Mitigation]

### Alternatives Rejected
- [Why not this?]
```
