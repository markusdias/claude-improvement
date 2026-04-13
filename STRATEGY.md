# STRATEGY: Claude Memory Graph System

**Status:** Approved (Consensus: PM + Kanban Coach + SAFe Agilist + PO Harness + Architect)  
**Version:** 1.0  
**Start Date:** 2026-04-14  
**Target Completion (Phase 1):** 2026-05-12

---

## Executive Summary

This project implements a **Semantic Memory Graph System** for Claude Code agents using MCP (Model Context Protocol) delegation. Goal: **80% token reduction + reusable context across all projects** while maintaining zero vendor lock-in.

**Investment:** 4 weeks (Phase 1)  
**ROI:** Break-even at ~200 sessions (~0.5 months at your usage)  
**Risk:** Minimal (MCP abstracts implementation details)

---

## Problem Statement

### Current State (Flat Memory)
```
Memory file grows → search becomes linear O(n)
                 → token overhead increases → agents slow down
                 → context becomes "noise" vs "signal"
                 → no relationships between memories
                 → multi-agent sharing is manual
```

### Target State (Graph Memory)
```
Semantic relationships tracked → search is O(log n) + smart ranking
                              → only relevant memories loaded
                              → automatic decay of old facts
                              → 7 relationship types (causal, solution, context, etc)
                              → 1 server, N agents, zero duplication
```

---

## Approved Architecture

### Design Principle: **Delegation, Not Embedding**

```
WRONG (❌ avoid):
  Skill carries memory logic + database lib
  → Skill bloats with dependencies
  → Database update → Skill update → redeploy everywhere
  → 3+ skills duplicate same code
  
RIGHT (✅ approved):
  Skill suggests "use MemoryGraph MCP at localhost:3001"
  Skill talks to server via standard protocol
  Database upgrade? Server updates, Skills don't know/care
```

### Stack Decision

| Layer | Choice | Why |
|-------|--------|-----|
| **Protocol** | MCP (Model Context Protocol) | Open standard, Anthropic-endorsed, zero vendor lock |
| **Database** | SQLite (Stage 1) → Neo4j (Stage 2, optional) | Zero-config now, clear upgrade path |
| **Server** | MemoryGraph MCP | 7 relationship types, ACID, active community |
| **Skill Framework** | Claude Code native (SKILL.md) | Composable, no external deps |
| **Agent Orchestration** | Claude Code native (framework-agnostic) | Works with any workflow — no external dependency |

### Why MCP Delegation Is Efficient

**Token Cost Comparison:**
```
Embedded approach:
  - Skill loads database lib (+50 tokens)
  - Tool definition always in context (+200 tokens)
  - 3 skills = 3x overhead
  → Total overhead: ~650 tokens/session

Delegated via MCP:
  - Skill only mentions "localhost:3001"
  - Tool definition loaded on-demand (Tool Search)
  - 1 server, N skills share context
  → Total overhead: ~50 tokens/session

Savings: 92% token reduction from architecture choice alone
```

**Upgrade Independence:**
```
MemoryGraph v1.0 → v1.5 (adds new relationship type)?
  Embedded: Redeploy 3 skills, test cross-project, risk breaking changes
  Delegated: Update server, restart, Skills auto-discover new relationship
```

---

## Staged Approach to Database

### Stage 1: SQLite + MemoryGraph (NOW)
- Zero infrastructure setup
- Embedded, single-file database
- Perfect for MVP validation
- No licensing costs

**Success Metrics:**
- Server health: <100ms response time
- Search accuracy: ≥95% semantic match to query intent
- Multi-agent: ≥2 concurrent agents using same server
- Cost: $0

### Stage 2: Neo4j (Trigger: if performance metrics indicate)
- **Gatilker:** Memory queries >100/day OR latency >50ms
- Full ACID graph database
- Native support for complex relationships
- Optional cloud or self-hosted

**Migration Path:**
```
SQLite ──(export)──> Neo4j
  ↑                    ↓
  └────(scripts)───────┘
  
Zero skill changes (MCP abstracts database layer)
```

### Stage 3: Zep (Optional, if temporal tracking needed)
- Bitemporal tracking (valid-time + system-time)
- Built for LLM agents
- Only if cross-project temporal analysis required

---

## Phase 1 Breakdown: 4 Weeks

### Week 1: Setup (Sprint 1)
**Goal:** MemoryGraph server running locally, folder structure ready

| Day | Task | Owner | Success Criteria |
|-----|------|-------|-----------------|
| 1-2 | Create repo structure, documentation | Marcus | Folder structure defined, STRATEGY.md reviewed |
| 3-4 | Install MemoryGraph, test locally | Marcus | `curl localhost:3001/health` returns 200 |
| 5 | Write install scripts, MCP config | Marcus | `npm run server:start` works in <30s |
| **Sprint Review** | Demo MemoryGraph server running | Marcus | Can connect via `claude mcp add` |

**Deliverables:**
- `/mcp-configs/memory-graph-server.json`
- `/install-requirements.sh`
- Server health check automation

### Week 2: Skill 1 (Sprint 2)
**Goal:** memory-graph-suggester skill working

| Day | Task | Owner |
|-----|------|-------|
| 1-2 | Write skill: detect server status, suggest install | Marcus |
| 3-4 | Integration test: run in any project context | Marcus |
| 5 | Documentation: INTEGRATION_GUIDE.md | Marcus |
| **Sprint Review** | Skill works in memory-orchestrator agent | Marcus |

**Deliverables:**
- `/skills/memory-graph-suggester/SKILL.md`
- Tested in ≥1 project (OrchaI or FaqZap)

### Week 3: Skills 2-3 + Agent 1 (Sprint 3)
**Goal:** semantic-search + audit + orchestration

| Task | Description |
|------|-------------|
| semantic-search-agent | Search memories by concept, not keyword |
| memory-audit-validator | Monitor decay, token cost, cleanup |
| memory-orchestrator | Coordinate all 3 skills |

**Integration:** Test together in real task (OrchaI debug session)

### Week 4: Integration + Go-Live (Sprint 4)
**Goal:** Phase 1 production-ready

| Task | Description |
|------|-------------|
| Native Claude Code integration | Any agent has memory context |
| Monitoring setup | Audit trails, metrics dashboard |
| Documentation | ARCHITECTURE.md, PERFORMANCE_METRICS.md |
| Release v0.1.0 | Tag main branch, announce |

---

## Success Metrics (Phase 1)

| Metric | Target | Measurement |
|--------|--------|------------|
| **Token Reduction** | ≥80% | Audit before/after on same task |
| **Search Latency** | <5ms | MemoryGraph metrics endpoint |
| **Multi-Agent Sharing** | ≥3 agents | Test with 3+ independent agents |
| **Memory Growth** | <1KB/month | graph.json size over 4 weeks |
| **Reliability** | 99.5% uptime | Server logs, health checks |
| **Cost** | $0 | No external services |

---

## Governance & Decision Framework

### Roles & Responsibilities

**Marcus (All Roles Consolidated)**
- **PM:** Backlog prioritization, sprint planning, stakeholder comms
- **Kanban Coach:** WIP limits, flow metrics, board management
- **SAFe Agilist:** Release planning, dependency management, portfolio alignment
- **PO Harness:** Feature scope definition, acceptance criteria, MVP validation
- **Architect:** Technical decisions, API design, code review

**Decision Record (ADR):**
All major decisions logged in `docs/DECISIONS.md`

### Git Workflow (Consensus-Approved)

```
Feature branches (feature/*)
  ↓ PR review (self + checklist)
  ↓ Merge → develop
  ↓ Sprint ends
  ↓ Merge → main (release tag v0.x.y)
```

**Pre-Merge Checklist:**
```markdown
## Self-Review Checklist
- [ ] Skill has SKILL.md with purpose + dependencies
- [ ] MCP server detection (not hardcoded paths)
- [ ] Backwards compatible or breaking change noted
- [ ] Tested in ≥1 live project (OrchaI/FaqZap)
- [ ] INTEGRATION_GUIDE.md updated
- [ ] No external vendor lock-in
- [ ] Token overhead acceptable (<100 tokens)
```

### Approval Gates

| Gate | Criteria | Approver |
|------|----------|----------|
| **Start Phase 1** | STRATEGY approved + repo setup | ✅ Done |
| **End Sprint 1** | MemoryGraph server healthy | Marcus (demo) |
| **End Sprint 2** | Skill 1 integrated, tested | Marcus (integration test) |
| **End Phase 1** | All 4 weeks complete, metrics hit | Marcus (release) |
| **Start Phase 2** | v0.1.0 released, 2 weeks stable | Marcus + metrics review |

---

## Risk Management

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|-----------|
| MemoryGraph server crashes | Low | Medium | Health checks every 30s, auto-restart |
| Token overhead grows | Low | Medium | Monitor per-session, warn if >50 tokens |
| MCP adoption slow in projects | Medium | Low | Integration examples in FaqZap + OrchaI |
| SQLite → Neo4j migration hard | Low | Low | Staging approach, clear migration scripts |
| Lock-in to MemoryGraph | **Very Low** | Medium | **MCP abstracts server, swap anytime** |

---

## Success Criteria for Phase 1

✅ **MUST HAVES:**
- [ ] MemoryGraph server runs stable on localhost:3001
- [ ] memory-graph-suggester skill works in ≥2 agents
- [ ] Search latency <5ms for typical queries
- [ ] Token overhead <50 per session
- [ ] Documentation complete (ARCHITECTURE.md, INTEGRATION_GUIDE.md)

✅ **SHOULD HAVES:**
- [ ] Tested in OrchaI + FaqZap with real tasks
- [ ] Monitoring/audit trails working
- [ ] Performance metrics dashboard

✅ **NICE TO HAVES:**
- [ ] Docker setup for easy onboarding
- [ ] Metrics exported to Prometheus
- [ ] Weekly automated audit reports

---

## Timeline & Milestones

```
2026-04-14 (Mon)     → Week 1 Sprint starts
2026-04-21 (Mon)     → Week 2 (Skill 1)
2026-04-28 (Mon)     → Week 3 (Skills 2-3 + Agent)
2026-05-05 (Mon)     → Week 4 (Integration + Release)
2026-05-12 (Mon)     → v0.1.0 Released ✅ Phase 1 Complete
```

**Weekly Ceremonies:**
- **Monday 10:00 AM** — Sprint planning (15 min)
- **Friday 4:00 PM** — Sprint review + demo (30 min)

---

## Budget & Resources

| Resource | Cost | Owner |
|----------|------|-------|
| Time (4 weeks × 5 days) | ~160 hours | Marcus |
| Infrastructure | $0 (local SQLite) | — |
| External services | $0 | — |
| **Total** | **$0** | — |

**ROI Calculation:**
```
Cost: 160 hours dev time
Benefit: 200 sessions × 80% token savings
       = 200 × $0.01 (est. savings per session)
       = $2,000 token savings (conservative)

Plus: Accelerated development across ALL projects
      (shared context, faster agent decisions)
      
Break-even: ~50 sessions (assumes 3-4 sessions/day)
           = ~2 weeks of usage
```

---

## Approval Sign-Off

**Consensus:** ✅ Approved

| Role | Name | Perspective |
|------|------|-------------|
| PM | Marcus | Scope manageable, 4-week sprint, clear go/no-go |
| Kanban Coach | Marcus | Flow-based (WIP limits), daily standup metrics |
| SAFe Agilist | Marcus | Aligned with PI planning, dependency-free |
| PO Harness | Marcus | MVP clear, features incremental, safe rollback |
| Architect | Marcus | Zero lock-in, MCP standard, upgrade path defined |

**Approved:** 2026-04-13  
**Phase 1 Starts:** 2026-04-14

---

## What's Next?

✅ Repository created  
✅ STRATEGY approved  
➡️ **Next Step:** Create initial folder structure + install MemoryGraph locally (Week 1)

Questions? See `/docs/DECISIONS.md` or this file's sections.
