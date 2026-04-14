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
  ./install-all.sh
```

Isso instala **tudo** automaticamente:
1. `memorygraphMCP` (via uv — instala uv se necessário)
2. Registra MCP no Claude Code (`--scope user`)
3. Skills e Agents em `~/.claude/`
4. Hook `memory_context_injector.py` em `~/.claude/hooks/`

**Pré-requisitos detectados automaticamente:** Python 3.10+ (instala via brew se necessário), uv (instala automaticamente), Claude CLI.

---

## How It Works

```
memorygraph bootstrap /path/to/project
      │
      ├── GitAnalyzer      → decisões, padrões, invariantes do git history
      ├── DocsAnalyzer     → README, ARCHITECTURE, CHANGELOG, CLAUDE.md
      └── CodeSignalAnalyzer → tech stack, Dockerfile, package.json
              │
              ▼ deduplica + extrai relacionamentos
      ┌───────────────────────────┐
      │  ~/.memorygraph/          │
      │  memories.db  (SQLite)    │  ← banco global, todos os projetos
      └───────────────────────────┘
              │                          │
              ▼                          ▼
      projeto/wiki/              projeto/CLAUDE.md
        index.md                   (seção Knowledge Base
        concepts/*.md               injetada automaticamente)
        decisions/*.md
        warnings/*.md
        rules/*.md
        file-map.json

Claude Code session
      │
      ├── Hook automático (UserPromptSubmit)
      │   └── injeta top-3 memories relevantes como contexto
      │
      └── MCP tools (memorygraph)
          ├── store_memory / recall_memories / search_memories
          ├── get_memory / update_memory
          ├── get_related_memories / create_relationship
          ├── contextual_search
          └── get_stats
```

**Decisões arquiteturais:**
- ✅ **stdio MCP, não HTTP** — Claude Code gerencia o processo
- ✅ **SQLite local** — zero cloud, dados seus
- ✅ **Banco global** (`~/.memorygraph/memories.db`) — um banco, todos os projetos, isolados por tag
- ✅ **Wiki em Markdown** — legível, versionável, editável por humanos
- ✅ **Fallback gracioso** — nunca bloqueia a tarefa se o MCP estiver down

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

### Bootstrap Engine (memorygraph/)
| Módulo | O que faz |
|--------|-----------|
| `memorygraph/bootstrap_project.py` | Orquestra o bootstrap: ingest → dedup → relacionamentos → wiki → DB |
| `memorygraph/ingest_engine.py` | Extrai memories por tipo: `decision`, `pattern`, `warning`, `invariant`, `context` |
| `memorygraph/wiki_generator.py` | Gera wiki Markdown + `file-map.json` + `rules/{domain}.md` |
| `memorygraph/database.py` | SQLite layer — `~/.memorygraph/memories.db` |
| `memorygraph/server.py` | MCP stdio server com 9 tools |
| `memorygraph/cli.py` | CLI: `bootstrap` / `sync` / `import` / `status` / `serve` |

### Instalação
| Script | What it does |
|--------|--------------|
| `install-all.sh` | **Instalação completa** (MCP + skills + agents + hooks) |
| `scripts/install-to-claude.sh` | Instala só skills e agents em `~/.claude/` |
| `scripts/uninstall-from-claude.sh` | Remoção limpa |
| `mcp-configs/install.sh` | Instala só o MemoryGraph MCP |
| `mcp-configs/health-check.sh` | Valida ambiente (7 verificações) |

### Utilitários
| Script | What it does |
|--------|--------------|
| `scripts/status.sh` | Dashboard unificado (human/JSON/short) |
| `scripts/weekly-report.sh` | Automação de sprint review |
| `scripts/benchmark.sh` | Medição de performance |
| `scripts/backup-memory.sh` | Exportar memories para JSON/SQLite |
| `scripts/restore-memory.sh` | Restaurar de backup |
| `scripts/migrate-flat-memory.sh` | Importar de `~/.claude/projects/*/memory/*.md` |
| `scripts/seed-memories.sh` | Bootstrap de contexto inicial |
| `scripts/seed-from-projects.sh` | Auto-detectar projetos e semear contextos |

### Hook Automático
| Arquivo | What it does |
|---------|--------------|
| `hooks/memory_context_injector.py` | Injeta context relevante antes de cada resposta |

### Tests
| Suite | Coverage |
|-------|----------|
| **Structural** (48 tests) | Files, directories, frontmatter, git, executables |
| **MCP Integration** (10 tests) | Python, uv, claude CLI, memorygraph, MCP status |
| **Semantic Memory** (10 tests) | store/recall/search via real MCP protocol |
| **Agent Flow** (22 tests) | Orchestration, pipelines, cross-references |

Run: `./tests/run-all.sh`

---

## Uso no Claude Code

### Passo 1 — Instalar uma vez (global)

```bash
git clone https://github.com/markusdias/claude-improvement && \
  cd claude-improvement/memory-graph && \
  ./install-all.sh
```

Reinicie o Claude Code. Verifique:

```bash
claude mcp list | grep memorygraph
# memorygraph: memorygraph  - ✓ Connected
```

---

### Passo 2 — Bootstrap do projeto (uma vez por projeto)

```bash
memorygraph bootstrap /caminho/do/seu/projeto
```

O que acontece:

```
[Bootstrap] Starting retroactive bootstrap of meu-projeto
[Ingest] Analyzing git history (last 12 months)...
  ✓ Git: 87 memories extracted
  ✓ Docs: 3 memories extracted
  ✓ Code: 5 memories extracted
[Compile] Processing 95 raw memories...
  ✓ Deduplicated: 95 → 72 memories
  ✓ Relationships: 43 created
[Wiki] Generating markdown files...
  ✓ Wiki generated: 18 files written to meu-projeto/wiki/
  ✓ Updated Knowledge Base section in CLAUDE.md
  ✓ MCP: 72 memories imported, 0 skipped (memory.db)

✅ Bootstrap complete in 4.2s
```

**Estrutura criada no projeto:**

```
meu-projeto/
├── wiki/
│   ├── index.md              ← mapa de todos os domínios
│   ├── log.md                ← histórico de bootstraps
│   ├── concepts/
│   │   ├── auth.md           ← decisões e padrões de autenticação
│   │   ├── database.md       ← migrações, schemas, pitfalls
│   │   └── api.md            ← endpoints, middleware, contratos
│   ├── decisions/
│   │   └── architecture.md   ← ADRs gerados do git history
│   ├── warnings/
│   │   └── issues.md         ← bugs conhecidos e riscos
│   └── rules/
│       └── auth.md           ← regras que devem ser mantidas
├── CLAUDE.md                 ← seção "Knowledge Base" injetada
└── .memory-graph-state.json  ← estado do último bootstrap (não commitar)
```

**Seção injetada no `CLAUDE.md` do projeto:**

```markdown
## Knowledge Base (wiki/)
Este projeto tem contexto semântico gerado automaticamente em `wiki/`.

Antes de qualquer tarefa significativa:
1. `wiki/warnings/issues.md` — bugs críticos conhecidos (ler sempre)
2. `wiki/index.md` — mapa de domínios
3. Domínios disponíveis: auth, database, api, deploy

Use `mcp__memorygraph__contextual_search` com palavras-chave da tarefa.
```

---

### Passo 3 — Uso diário (automático)

O hook `memory_context_injector.py` detecta se o projeto tem `wiki/` e injeta automaticamente as memories mais relevantes antes de cada resposta — sem você precisar fazer nada.

**Exemplo:** você digita `"por que o JWT está falhando?"` e o Claude recebe junto:

```
📚 Project context:

1. JWT sem resourceId deixa board pessoal vazio (warning)
   Verificar buildJwtPayload em routes/auth.ts. O campo resourceId é obrigatório...

2. Auth middleware rewrite — compliance session tokens (decision)
   Legal flagou armazenamento de tokens. Reescrita obrigatória antes de 2026-05...
```

---

### Passo 4 — Consultas manuais no Claude Code

Quando precisar de contexto específico, use as MCP tools diretamente no chat:

```
# Busca por palavra-chave (título ou conteúdo)
mcp__memorygraph__recall_memories("JWT session token")

# Busca por tags — mais precisa
mcp__memorygraph__search_memories(tags=["auth"], project_id="meu-projeto")

# Busca combinada: projeto + keyword
mcp__memorygraph__contextual_search("migration bug", project_id="meu-projeto")

# Ver o que tem no banco
mcp__memorygraph__get_stats()

# Buscar relacionados a um ID
mcp__memorygraph__get_related_memories(id="a1b2c3d4e5f6", depth=2)
```

---

### Passo 5 — Sync incremental (após novos commits)

```bash
memorygraph sync /caminho/do/projeto
```

Detecta apenas os commits novos desde o último bootstrap e atualiza wiki + banco:

```
[Sync] Detected 5 new commits since abc1234
[Sync] Extracted 3 memories from new commits
[Wiki] Updating concept pages for new memories...
  ✓ Updated 2 concept pages
  ✓ MCP: 3 memories imported to memory.db

✅ Sync complete in 0.8s
```

---

### Outros comandos CLI

```bash
# Ver estatísticas do banco global
memorygraph status

# Ver estatísticas filtradas por projeto
memorygraph status /caminho/do/projeto

# Importar memories manualmente (formato JSON)
memorygraph import --input memories.json --skip-duplicates

# Forçar re-bootstrap completo
memorygraph sync /caminho/do/projeto --force
```

---

### O que commitar no git?

```gitignore
# Adicionar ao .gitignore do projeto
.memory-graph-state.json
```

O `wiki/` você decide:
- **Commitar** → histórico semântico versionado, útil para equipes
- **Não commitar** → mais leve, regenerado com `memorygraph bootstrap`

O banco `~/.memorygraph/memories.db` é local, nunca vai para o git.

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

**Status:** 🚀 **Phase 2 Complete** — Loop fechado: bootstrap → wiki → contexto automático  
**Próximo:** Phase 3 (bootstrap CLI, cross-project learning, search semântico avançado)  
**Owner:** [@markusdias](https://github.com/markusdias)
