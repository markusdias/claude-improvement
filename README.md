# claude-improvement

> **Monorepo de skills, agents e ferramentas** para Claude Code. Cada subpasta é um pacote independente, framework-agnostic, portável.

![Monorepo](https://img.shields.io/badge/structure-monorepo-purple)
![Packages](https://img.shields.io/badge/packages-1-blue)
![License](https://img.shields.io/badge/license-MIT-blue)

---

## Filosofia

Um único repositório, múltiplos pacotes focados. Cada pacote:

- ✅ **Independente** — funciona sozinho, sem dependências de outros pacotes
- ✅ **Portável** — `git clone` + install = ready em qualquer máquina
- ✅ **Framework-agnostic** — sem amarração com GSD, workflows ou convenções externas
- ✅ **Self-contained** — seus próprios scripts, testes, docs, exemplos
- ✅ **Testável** — suite de testes própria que valida tudo

O diretório raiz contém apenas infraestrutura comum (git, index) e os pacotes.

---

## Pacotes

### 📦 [memory-graph/](memory-graph/)

**Sistema de memória semântica** para Claude Code via MemoryGraph MCP.

| Atributo | Valor |
|---|---|
| **Status** | ✅ v0.1.0 — Production Ready |
| **Tests** | 158/158 passing (100%) |
| **MCP** | memorygraphMCP 0.12.4 (stdio) |
| **Backend** | SQLite (local, zero cloud) |
| **Token reduction** | ~83% vs flat memory (projetado) |
| **Framework deps** | 0 |

**Features:**
- 3 skills: `memory-graph-suggester`, `semantic-search-agent`, `memory-audit-validator`
- 1 agent: `memory-orchestrator`
- Scripts completos: install, uninstall, status, backup/restore, migrate, seed, benchmark
- Docs: ARCHITECTURE, INTEGRATION_GUIDE, PERFORMANCE, INSTALLATION, DECISIONS
- Testes reais via MCP stdio protocol (store_memory, recall_memories, search_memories)

**Install:**
```bash
cd memory-graph
./mcp-configs/install.sh
./scripts/install-to-claude.sh
./scripts/status.sh
```

Ver [memory-graph/README.md](memory-graph/README.md) para detalhes.

---

## Estrutura do Monorepo

```
claude-improvement/                  ← este repositório
├── README.md                        ← você está aqui (index)
├── .gitignore                       ← comum a todos os pacotes
├── .git/
│
└── memory-graph/                    ← pacote: memory system
    ├── README.md                    (docs próprias do pacote)
    ├── STRATEGY.md
    ├── GOVERNANCE.md
    ├── CHANGELOG.md
    ├── QUICKSTART.md
    ├── skills/
    │   ├── memory-graph-suggester/
    │   ├── semantic-search-agent/
    │   └── memory-audit-validator/
    ├── agents/
    │   └── memory-orchestrator.md
    ├── mcp-configs/
    ├── scripts/                     (install, status, backup, etc)
    ├── tests/
    ├── docs/
    └── examples/

# Futuros pacotes (espaço reservado):
# ├── other-skill/
# ├── another-package/
# └── ...
```

---

## Adicionar um Novo Pacote

Convenção mínima para manter consistência:

```
claude-improvement/novo-pacote/
├── README.md              # visão geral, install, uso
├── skills/*/SKILL.md      # (opcional) skills deste pacote
├── agents/*.md            # (opcional) agents deste pacote
├── scripts/               # (opcional) install, status, etc
│   ├── install-to-claude.sh
│   └── status.sh
├── tests/run-all.sh       # suite de testes
├── docs/                  # documentação técnica
└── CHANGELOG.md           # histórico de versões
```

### Passos para criar

1. **Criar pasta**:
   ```bash
   mkdir -p novo-pacote/{skills,agents,scripts,tests,docs,examples}
   ```

2. **Copiar templates** (opcional, do memory-graph):
   ```bash
   cp memory-graph/scripts/install-to-claude.sh novo-pacote/scripts/
   cp memory-graph/tests/run-all.sh novo-pacote/tests/
   ```

3. **Ajustar paths** — scripts usam `PROJECT_DIR=$(dirname $SCRIPT_DIR)` relativo, então funcionam da subpasta sem alteração.

4. **README mínimo**:
   ```markdown
   # novo-pacote
   > O que faz, para quem, como instalar.
   ```

5. **Atualizar este README raiz**: adicionar entrada na seção "Pacotes" acima.

6. **Commit**:
   ```bash
   git add novo-pacote/
   git commit -m "feat(novo-pacote): add new package"
   ```

---

## Princípios do Monorepo

### ✅ O que fazer

- **Um pacote = um foco claro** — não misturar responsabilidades
- **Self-contained** — cada pacote deve rodar sozinho
- **Paths relativos** nos scripts (`PROJECT_DIR=$(dirname ...)`)
- **Testes próprios** — cada pacote com sua suite
- **Docs próprias** — cada pacote com seu README completo
- **CHANGELOG por pacote** — versões independentes

### ❌ O que evitar

- **Cross-package imports** — pacotes não devem depender uns dos outros
- **Path hardcoded** absoluto em scripts (use `$SCRIPT_DIR`)
- **README global inchado** — cada pacote explica a si mesmo
- **Versionamento compartilhado** — cada pacote tem seu próprio `CHANGELOG.md`
- **Ferramenta embutida** — skills apontam para MCP externos, não duplicam

---

## Git Workflow

Mesmo workflow para todos os pacotes:

```
feature/package-name-description
  ↓ PR
main (tag v0.x.y)
```

**Tags** são específicas por pacote quando necessário:
- `v0.1.0-memory-graph` — release do memory-graph
- `v0.1.0-novo-pacote` — release do novo pacote

Ou usar tags genéricas se as releases estiverem alinhadas.

---

## Quick Commands

```bash
# Status geral de um pacote
cd memory-graph && ./scripts/status.sh

# Rodar todos os testes de um pacote
cd memory-graph && ./tests/run-all.sh

# Instalar um pacote no Claude Code global
cd memory-graph && ./scripts/install-to-claude.sh
```

---

## Repositório

- **GitHub:** https://github.com/markusdias/claude-improvement
- **Owner:** [@markusdias](https://github.com/markusdias)
- **License:** MIT
- **Estrutura:** Monorepo (multi-package)

---

## Pacotes Planejados (roadmap)

Ideias para pacotes futuros — cada um virando uma subpasta:

- [ ] `code-review-skills` — análise de PRs e code review automatizado
- [ ] `design-system-helper` — templates de design tokens, MASTER.md
- [ ] `deploy-pipeline` — automação de deploy multi-ambiente
- [ ] `testing-toolkit` — templates de teste para vários stacks
- [ ] `security-audit` — skills de auditoria de segurança

Prioridade e ordem: a ser definida.

---

**Próximo passo:** Explorar `memory-graph/` para ver o primeiro pacote em ação.

```bash
cd memory-graph
cat README.md
./scripts/status.sh
```
