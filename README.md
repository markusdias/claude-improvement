# Claude Improvement: Memory Graph + Multi-Agent System

> **Performance + Eficiência + Eficacia** for any development project on your machine.

Performance 🚀 | Eficiência 💰 | Eficacia ✅

## Vision

A unified memory + graph system for Claude Code agents to share context, reduce token costs, and accelerate development across all your projects (FaqZap, OrchaI, etc).

**Key Metrics:**
- 📊 Token reduction: -80% (via semantic search)
- ⚡ Search latency: <5ms (vs. 500ms+ linear)
- 🔄 Multi-agent sharing: 1 MCP server, N agents
- 💾 Memory growth: Linear (~1KB/month) not exponential

## Quick Start

```bash
# 1. Clone & setup
git clone https://github.com/markusdias/claude-improvement.git
cd claude-improvement
npm install

# 2. Start MemoryGraph MCP server
npm run server:start

# 3. Load a skill
claude agent run memory-orchestrator
```

## Architecture

```
Claude Code
  ↓ (MCP Protocol)
Memory Orchestrator (Agent)
  ├─ Memory Graph Suggester (Skill)
  ├─ Semantic Search Agent (Skill)
  └─ Memory Audit Validator (Skill)
  ↓ (MCP)
MemoryGraph Server (localhost:3001)
  ↓
SQLite (embedded, zero-config)
```

**Why this design?**
- ✅ Delegated tools (not embedded) → upgrades independent
- ✅ MCP as standard protocol → reusable across projects
- ✅ Staged approach → SQLite now, Neo4j later if needed
- ✅ Zero vendor lock-in → all data is yours, locally

## Roadmap

### Phase 1: Setup (Week 1-4)
- [ ] MemoryGraph MCP server setup
- [ ] memory-graph-suggester skill
- [ ] Integration tests

### Phase 2: Search Intelligence (Week 5-8)
- [ ] semantic-search-agent
- [ ] memory-audit-validator
- [ ] Cross-project discovery

### Phase 3: Agent Coordination (Week 9-12)
- [ ] memory-orchestrator agent
- [ ] Native Claude Code integration (any project)
- [ ] Weekly audits

### Phase 4: Multi-Project Learning (Week 13+)
- [ ] Share memory between FaqZap + OrchaI + others
- [ ] Cross-project pattern detection
- [ ] Cost analytics

## Project Structure

```
claude-improvement/
├── README.md (this file)
├── STRATEGY.md (strategic decisions)
├── ARCHITECTURE.md (technical deep-dive)
├── skills/
│   ├── memory-graph-suggester/
│   ├── semantic-search-agent/
│   └── memory-audit-validator/
├── agents/
│   ├── memory-orchestrator.md
│   └── graph-health-auditor.md
├── mcp-configs/
│   ├── memory-graph-server.json
│   ├── install-requirements.sh
│   └── docker-compose.yml (optional)
├── docs/
│   ├── INTEGRATION_GUIDE.md
│   ├── PERFORMANCE_METRICS.md
│   └── TROUBLESHOOTING.md
└── tests/
    ├── skill-tests.js
    └── integration-tests.js
```

## Governance

**Repository Owner:** Marcus Dias (@markusdias)

**Branch Strategy:**
- `main` — Production ready (releases only)
- `develop` — Integration branch (sprints merge here)
- `feature/*` — Individual skills/agents
- `release/*` — Release prep (hotfixes)

**Git Workflow:**
```
feature/ → PR → develop → (sprint review) → main (release tag)
```

**Decision Makers:**
- **PM**: Sprint planning, roadmap prioritization
- **PO Harness**: Feature scope, MVP definition
- **SAFe Agilist**: Release planning, dependency management
- **Kanban Coach**: WIP limits, flow optimization
- **Architect**: Technical decisions, API design

## Key Files

- **STRATEGY.md** — Why this architecture, comparison with alternatives, ROI
- **ARCHITECTURE.md** — MCP servers, skill APIs, agent coordination
- **INTEGRATION_GUIDE.md** — How to use in FaqZap, OrchaI, etc

## Contributing

All changes go through git workflow:
1. Create branch `feature/your-skill`
2. Add/modify files
3. Self-review against checklist (see CONTRIBUTING.md)
4. Create PR → develop
5. Merge after sprint review

## Questions?

- Technical: See ARCHITECTURE.md
- Integration: See INTEGRATION_GUIDE.md
- Performance: See PERFORMANCE_METRICS.md

---

**Status:** 🚀 Launching Phase 1 — 2026-04-14  
**Next Sprint Review:** 2026-04-21
