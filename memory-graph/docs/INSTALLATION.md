# Guia de Instalação: MemoryGraph MCP

**Status:** Guia oficial para o projeto claude-improvement  
**Plataforma:** macOS (Apple Silicon + Intel)  
**Última atualização:** 2026-04-13

---

## Visão Geral

O MemoryGraph é um servidor MCP (Model Context Protocol) **stdio-based** — ele não usa portas HTTP. Claude Code gerencia o processo automaticamente quando configurado.

```
Claude Code
  ↓ (stdio MCP)
memorygraph (processo Python gerenciado pelo Claude Code)
  ↓
SQLite (~/.memorygraph/memory.db)
```

---

## Pré-Requisitos

| Requisito | Versão | Como Verificar | Como Instalar |
|-----------|--------|----------------|---------------|
| **Python** | 3.10+ | `python3 --version` | `brew install python@3.11` |
| **uv** | qualquer | `uv --version` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **Claude CLI** | qualquer | `claude --version` | https://claude.ai/code |

### Verificação Rápida
```bash
python3 --version   # deve ser 3.10+
uv --version        # deve aparecer
claude --version    # deve aparecer
```

> **Sua máquina:** Python 3.9.6 detectado (abaixo do mínimo). Ver seção "Atualizar Python" abaixo.

---

## Instalação

### Opção A: Script Automático (Recomendado)
```bash
cd /Volumes/HDextMacMini/projetos-DEV/claude-improvement
chmod +x mcp-configs/install.sh
./mcp-configs/install.sh
```

O script verifica pré-requisitos, instala e registra no Claude Code automaticamente.

### Opção B: Manual (Passo a Passo)

#### 1. Instalar MemoryGraph
```bash
# Com uv (recomendado — já instalado na sua máquina)
uv tool install memorygraphMCP

# Com pipx (alternativa)
pipx install memorygraphMCP
```

#### 2. Verificar Instalação
```bash
memorygraph --version
memorygraph --health
```

#### 3. Registrar no Claude Code
```bash
# Backend SQLite (padrão, recomendado para Phase 1)
claude mcp add --scope user memorygraph -- memorygraph --profile extended

# Verificar
claude mcp list
# → deve mostrar: memorygraph ... ✓ Connected
```

#### 4. Reiniciar Claude Code
Necessário para que o novo MCP seja carregado.

---

## Atualizar Python (Se Necessário)

Sua máquina tem Python 3.9.6. Para MemoryGraph, precisa 3.10+:

### Via Homebrew (Recomendado)
```bash
brew install python@3.11
# Adicionar ao PATH se necessário
echo 'export PATH="/opt/homebrew/opt/python@3.11/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

python3 --version  # deve mostrar 3.11.x
```

### Via pyenv (Alternativa)
```bash
brew install pyenv
pyenv install 3.11
pyenv global 3.11

python3 --version  # deve mostrar 3.11.x
```

> **Nota:** O Python do sistema (3.9.6) permanece intacto. O 3.11 fica paralelo.

---

## Configuração: Backends

### SQLite (Phase 1 - Padrão)
Zero configuração. Banco de dados local em `~/.memorygraph/memory.db`.

```bash
claude mcp add --scope user memorygraph -- memorygraph --profile extended
```

### Neo4j (Phase 2 - Opcional)

Instalar com suporte a Neo4j:
```bash
uv tool install "memorygraphMCP[neo4j]"
```

Configurar:
```bash
claude mcp add --scope user memorygraph \
  --env MEMORY_BACKEND=neo4j \
  --env MEMORY_NEO4J_URI=bolt://localhost:7687 \
  --env MEMORY_NEO4J_USER=neo4j \
  --env MEMORY_NEO4J_PASSWORD=SEU_PASSWORD \
  -- memorygraph --profile extended
```

**Quando migrar para Neo4j?** (Trigger definido no ADR-002)
- Queries de memória > 100/dia, OU
- Latência de busca perceptível, OU
- Grafo > 10MB

---

## Tool Profiles

| Profile | Tools | Descrição |
|---------|-------|-----------|
| `core` | 9 | Essenciais: store, recall, search, relationships |
| `extended` | 12 | Completo: + analytics, timeline, find_related |

Recomendado para uso geral: `extended`

---

## Verificação de Saúde

### Verificação Rápida
```bash
claude mcp list
# → memorygraph ... ✓ Connected

memorygraph --health
```

### Verificação Completa (Script)
```bash
./mcp-configs/health-check.sh

# Output JSON (para automação):
./mcp-configs/health-check.sh --json
```

### Verificação Manual
```bash
# 1. Instalação
command -v memorygraph && memorygraph --version

# 2. MCP registrado
claude mcp list | grep memorygraph

# 3. Status
memorygraph --show-config
```

---

## Desinstalar

```bash
# Remover do Claude Code
claude mcp remove memorygraph

# Desinstalar binário
uv tool uninstall memorygraphMCP
# ou: pipx uninstall memorygraphMCP

# Remover banco de dados (CUIDADO: perde todas as memórias)
# rm ~/.memorygraph/memory.db
```

---

## Troubleshooting

### `memorygraph: command not found`
```bash
# Verificar instalação
uv tool list | grep memorygraph

# Reinstalar
uv tool install memorygraphMCP

# Verificar PATH
echo $PATH
which memorygraph
```

### MCP aparece mas não conecta
```bash
# Remover e re-registrar
claude mcp remove memorygraph
claude mcp add --scope user memorygraph -- memorygraph --profile extended

# Reiniciar Claude Code
```

### `Python 3.10+ required`
```bash
brew install python@3.11
# MemoryGraph usará Python 3.11 automaticamente via uv
```

### Banco de dados corrompido
```bash
# Verificar
memorygraph --health

# Backup + reset (perde memórias)
cp ~/.memorygraph/memory.db ~/.memorygraph/memory.db.backup
rm ~/.memorygraph/memory.db

# MemoryGraph recria o banco automaticamente
```

### Atualizar MemoryGraph
```bash
uv tool upgrade memorygraphMCP
# Skills não precisam mudar — MCP abstrai a versão
```

---

## Informações Técnicas

| Detalhes | Valor |
|----------|-------|
| **Protocolo** | MCP (Model Context Protocol) stdio |
| **Linguagem** | Python 3.10+ |
| **Banco Padrão** | SQLite (`~/.memorygraph/memory.db`) |
| **Bancos Alternativos** | Neo4j, FalkorDB, Memgraph, Turso |
| **Tools (extended)** | 12 ferramentas MCP |
| **Relacionamentos** | 7 tipos (causal, solution, context, learning, similarity, workflow, quality) |
| **Instalação** | `pipx install memorygraphMCP` |
| **Repositório** | https://github.com/memory-graph/memory-graph |

---

## Variáveis de Ambiente Completas

```bash
# Backend
MEMORY_BACKEND=sqlite              # sqlite, neo4j, falkordblite, turso
MEMORY_SQLITE_PATH=~/.memorygraph/memory.db

# Neo4j (se MEMORY_BACKEND=neo4j)
MEMORY_NEO4J_URI=bolt://localhost:7687
MEMORY_NEO4J_USER=neo4j
MEMORY_NEO4J_PASSWORD=seu-password

# FalkorDB (se MEMORY_BACKEND=falkordblite)
MEMORY_FALKORDBLITE_HOST=localhost
MEMORY_FALKORDBLITE_PORT=6379

# Turso Cloud (se MEMORY_BACKEND=turso)
MEMORY_TURSO_URL=libsql://xxx.turso.io
MEMORY_TURSO_AUTH_TOKEN=eyJ...

# Gerais
MEMORY_TOOL_PROFILE=extended       # core (9 tools) ou extended (12 tools)
MEMORY_LOG_LEVEL=INFO              # DEBUG, INFO, WARNING, ERROR
```

---

## Integração com Outros Projetos

Após instalar, o MemoryGraph fica disponível em **qualquer projeto** usando Claude Code na sua máquina. O MCP é global (`--scope user`).

**Uso no FaqZap:**
```
Ao iniciar sessão FaqZap → memory-orchestrator detecta contexto FaqZap
                         → recall_memories("faqzap") → contexto relevante
                         → tarefas ficam mais rápidas (menos tokens)
```

**Uso no OrchaI:**
```
Sessão OrchaI → recall_memories("orchai agent decisions")
              → retorna decisões arquiteturais anteriores
              → não precisa re-explicar contexto
```

---

## Scripts Disponíveis

```bash
./mcp-configs/install.sh          # Instalação completa
./mcp-configs/health-check.sh     # Verificação de saúde
./mcp-configs/health-check.sh --json  # JSON para automação
```

---

## Próximos Passos

1. ✅ Leia este guia
2. Instale Python 3.10+ (se necessário)
3. Execute `./mcp-configs/install.sh`
4. Reinicie Claude Code
5. Teste: `claude mcp list | grep memorygraph`
6. Explore as ferramentas: use `recall_memories("test")`
