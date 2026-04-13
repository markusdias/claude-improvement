# memory-graph: Semantic Memory System for Claude Code

> **Framework-agnostic memory graph** for any Claude Code project on any machine.
>
> 📦 Part of the [claude-improvement](../README.md) monorepo — see the root README for other packages.

![Status](https://img.shields.io/badge/Phase_1-Complete-green)
![Tests](https://img.shields.io/badge/tests-160/160_passing-green)
![License](https://img.shields.io/badge/license-MIT-blue)
![Framework](https://img.shields.io/badge/framework-agnostic-purple)

---

## What is this?

A production-ready system that gives Claude Code **persistent semantic memory** across sessions:

- 🧠 **Semantic search** (not keyword) via MemoryGraph MCP
- 💾 **Local-first** storage (SQLite, zero cloud)
- 📉 **~83% token reduction** vs. flat memory (projected)
- 🔌 **MCP delegation** — tools upgrade independently
- 🌍 **Portable** — works on any machine with Claude Code
- 🚀 **Framework-agnostic** — no GSD/other dependencies

---

## One-Liner Install

```bash
git clone https://github.com/markusdias/claude-improvement && \
  cd claude-improvement/memory-graph && \
  ./mcp-configs/install.sh && \
  ./scripts/install-to-claude.sh && \
  ./scripts/status.sh
```

**Prerequisites:** macOS, Python 3.10+ (or `brew install python@3.11`), [uv](https://github.com/astral-sh/uv), Claude CLI.

---

## How It Works

```
Claude Code session
      │
      ▼
┌──────────────────────┐
│ memory-orchestrator  │  ← Agent: decides when/how to use memory
│   (your decisions)   │
└──────────┬───────────┘
           │ coordinates
           ▼
┌──────────────────────┐
│ Skills (3)           │
│  • graph-suggester   │  ← Health check + install suggestions
│  • semantic-search   │  ← Recall + find_related + filtered search
│  • audit-validator   │  ← Weekly audits + decay detection
└──────────┬───────────┘
           │ stdio MCP
           ▼
┌──────────────────────┐
│ memorygraphMCP       │  ← External Python tool (managed by Claude Code)
│   v0.12.4            │
└──────────┬───────────┘
           │
           ▼
   ~/.memorygraph/memory.db  (SQLite, local)
```

**Key architectural decisions:**
- ✅ **Delegation, not embedding** — skills point to external tool, never embed it
- ✅ **stdio MCP, not HTTP** — Claude Code manages process lifecycle
- ✅ **SQLite Phase 1** — clear upgrade path to Neo4j if needed
- ✅ **No vendor lock-in** — all data is yours, locally
- ✅ **Graceful fallback** — never blocks tasks if MCP is down

---

## Features

### Installed Skills
| Skill | Purpose |
|-------|---------|
| `memory-graph-suggester` | Detects MCP status, suggests installation |
| `semantic-search-agent` | 3 search strategies with relevance scoring |
| `memory-audit-validator` | Weekly health audits, decay detection |

### Installed Agent
| Agent | Purpose |
|-------|---------|
| `memory-orchestrator` | Session/task/end flows, token budget enforcement |

### Scripts
| Script | What it does |
|--------|--------------|
| `scripts/install-to-claude.sh` | Install skills globally (`~/.claude/`) |
| `scripts/uninstall-from-claude.sh` | Clean removal |
| `scripts/status.sh` | Unified dashboard (human/JSON/short) |
| `scripts/weekly-report.sh` | Sprint review automation |
| `scripts/benchmark.sh` | Performance measurement |
| `scripts/backup-memory.sh` | Export memories to JSON/SQLite |
| `scripts/restore-memory.sh` | Restore from backup |
| `scripts/migrate-flat-memory.sh` | Import from `~/.claude/projects/*/memory/*.md` |
| `scripts/seed-memories.sh` | Bootstrap initial context |
| `scripts/seed-from-projects.sh` | Auto-detect projects and seed contexts |
| `mcp-configs/install.sh` | Install MemoryGraph MCP server |
| `mcp-configs/health-check.sh` | Validate environment (7 checks) |

### Tests
| Suite | Coverage |
|-------|----------|
| **Structural** (48 tests) | Files, directories, frontmatter, git, executables |
| **MCP Integration** (10 tests) | Python, uv, claude CLI, memorygraph, MCP status |
| **Semantic Memory** (10 tests) | store/recall/search via real MCP protocol |
| **Agent Flow** (22 tests) | Orchestration, pipelines, cross-references |

Run: `./tests/run-all.sh`

---

## Typical Workflow

1. **One-time setup:**
   ```bash
   ./mcp-configs/install.sh
   ./scripts/install-to-claude.sh
   ./scripts/seed-memories.sh
   ```

2. **Daily:** Just use Claude Code normally. Memory happens automatically:
   - Start session → orchestrator loads project context
   - Work on task → relevant memories surface
   - Solve something new → orchestrator stores learning

3. **Weekly (Friday):**
   ```bash
   ./scripts/weekly-report.sh
   ```

4. **Monthly:**
   ```bash
   ./scripts/backup-memory.sh
   ./scripts/benchmark.sh
   ```

---

## Documentation

| Doc | What's inside |
|-----|---------------|
| **[README.md](README.md)** | This file — project overview |
| **[QUICKSTART.md](QUICKSTART.md)** | Week 1 getting started |
| **[STRATEGY.md](STRATEGY.md)** | Why this architecture, 4-week roadmap |
| **[GOVERNANCE.md](GOVERNANCE.md)** | Decision framework (PM/Kanban/SAFe/PO/Arch) |
| **[CHANGELOG.md](CHANGELOG.md)** | Version history |
| **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** | Deep technical dive |
| **[docs/INTEGRATION_GUIDE.md](docs/INTEGRATION_GUIDE.md)** | How to use daily |
| **[docs/PERFORMANCE.md](docs/PERFORMANCE.md)** | Benchmarks and targets |
| **[docs/INSTALLATION.md](docs/INSTALLATION.md)** | Complete setup guide |
| **[docs/DECISIONS.md](docs/DECISIONS.md)** | 8 Architecture Decision Records |
| **[examples/README.md](examples/README.md)** | Seed templates and patterns |

---

## Repository Structure

```
claude-improvement/
├── README.md                       # ← you are here
├── QUICKSTART.md, STRATEGY.md, GOVERNANCE.md, CHANGELOG.md, RECAP.md
├── .gitignore
│
├── skills/
│   ├── memory-graph-suggester/SKILL.md
│   ├── semantic-search-agent/SKILL.md
│   └── memory-audit-validator/SKILL.md
│
├── agents/
│   └── memory-orchestrator.md
│
├── mcp-configs/
│   ├── install.sh
│   ├── health-check.sh
│   └── claude-mcp-config.json
│
├── scripts/
│   ├── install-to-claude.sh
│   ├── uninstall-from-claude.sh
│   ├── status.sh
│   ├── weekly-report.sh
│   ├── benchmark.sh
│   ├── backup-memory.sh
│   ├── restore-memory.sh
│   ├── migrate-flat-memory.sh
│   ├── seed-memories.sh
│   └── seed-from-projects.sh
│
├── tests/
│   ├── run-all.sh
│   └── test-mcp-operations.py
│
├── examples/
│   ├── README.md
│   └── seed-memories.json
│
└── docs/
    ├── ARCHITECTURE.md
    ├── INTEGRATION_GUIDE.md
    ├── PERFORMANCE.md
    ├── INSTALLATION.md
    └── DECISIONS.md
```

---

## Key Metrics

| Metric | Status |
|--------|--------|
| **Phase 1** | ✅ Complete |
| **Tests passing** | 82/84 (97%) |
| **Framework dependencies** | 0 (fully agnostic) |
| **Cost** | $0 (local SQLite) |
| **Token reduction (projected)** | ~83% |
| **Search latency target** | <5ms |
| **Memory overhead/session** | <250 tokens |

---

## Contributing

Fork, branch, PR. Self-review with this checklist:

- [ ] Skill/agent follows frontmatter convention
- [ ] MCP delegation (never embeds tools)
- [ ] Tested in ≥1 live project
- [ ] Docs updated
- [ ] No framework dependencies
- [ ] Backward compatible

Git workflow: `feature/*` → `main` (with release tag).

---

## Troubleshooting

### Nothing works after clone
```bash
./scripts/status.sh
```

### MCP not connected
```bash
claude mcp list | grep memorygraph
# If missing:
./mcp-configs/install.sh
# Restart Claude Code
```

### Skills not discovered
```bash
./scripts/install-to-claude.sh
# Restart Claude Code
```

### Performance issues
```bash
./scripts/benchmark.sh
# See docs/PERFORMANCE.md for targets
```

---

## License

MIT — use freely, modify freely, no warranty.

---

## Acknowledgements

- [MemoryGraph](https://github.com/memory-graph/memory-graph) — the excellent open-source MCP server powering the storage
- [Anthropic](https://anthropic.com) — Claude Code and MCP protocol
- [uv](https://github.com/astral-sh/uv) — fast Python package manager

---

**Status:** 🚀 **Phase 1 Complete** — Ready for production use  
**Next:** Phase 2 (advanced search, cross-project learning)  
**Owner:** [@markusdias](https://github.com/markusdias)
