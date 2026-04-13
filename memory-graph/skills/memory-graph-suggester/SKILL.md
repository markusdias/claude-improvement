---
name: memory-graph-suggester
description: Detects if MemoryGraph MCP is available and suggests installation steps when not present. First point of contact for semantic memory in Claude Code.
version: 0.1.0
author: markusdias
requires_tools: [Bash]
tags: [memory, mcp, setup, suggester]
---

# Memory Graph Suggester

## Purpose

Detecta se o MemoryGraph MCP está instalado e funcionando. Se não estiver, fornece instruções claras de instalação. Se estiver, exibe status e ferramentas disponíveis.

**Este é o ponto de entrada para o sistema de memória semântica.**

---

## When to Trigger

Use este skill quando:
- Iniciando uma nova sessão de trabalho (auto-verificação)
- O usuário menciona "memória", "contexto anterior", "lembrar"
- Um agente quer armazenar ou recuperar memórias
- Antes de usar qualquer tool do MemoryGraph

---

## Step 1: Detect Status

Verificar se MemoryGraph está disponível:

```bash
# Verificar se MCP está registrado e conectado
claude mcp list 2>/dev/null | grep memorygraph
```

**Interpretar resultado:**
- `memorygraph ... ✓ Connected` → Status: **HEALTHY** → Ir para Step 3
- `memorygraph ... ✗ Failed` → Status: **DEGRADED** → Ir para Step 2b
- Nenhuma linha com "memorygraph" → Status: **NOT INSTALLED** → Ir para Step 2a

---

## Step 2a: NOT INSTALLED — Sugerir Instalação

Quando MemoryGraph não está instalado, informar o usuário:

```
MemoryGraph MCP não detectado.

Para ativar memória semântica (-80% tokens, context compartilhado):

  INSTALAÇÃO RÁPIDA:
  cd /Volumes/HDextMacMini/projetos-DEV/claude-improvement
  chmod +x mcp-configs/install.sh
  ./mcp-configs/install.sh

  Ou manualmente:
  uv tool install memorygraphMCP
  claude mcp add --scope user memorygraph -- memorygraph --profile extended

  Depois: Reinicie o Claude Code.

  Documentação: https://github.com/memory-graph/memory-graph
```

**Importante:**
- NÃO instalar automaticamente sem permissão do usuário
- NÃO falhar a tarefa principal por causa disso
- Continuar com flat memory como fallback
- Registrar aviso no log, não travar fluxo

---

## Step 2b: DEGRADED — Diagnosticar

Quando MCP está registrado mas com falha:

```bash
# Diagnóstico
memorygraph --health 2>/dev/null || echo "memorygraph: command not found"
```

Informar:
```
MemoryGraph registrado, mas não conectou.

Possíveis causas:
  1. Python 3.10+ não disponível: python3 --version
  2. memorygraph não instalado: command -v memorygraph
  3. PATH desatualizado: which memorygraph

Reparar:
  ./mcp-configs/install.sh
  claude mcp remove memorygraph
  claude mcp add --scope user memorygraph -- memorygraph --profile extended
  Reinicie o Claude Code.
```

---

## Step 3: HEALTHY — Reportar Status

Quando MemoryGraph está funcionando:

```
MemoryGraph MCP: ✓ Conectado

  Backend: SQLite (local, zero config)
  Profile: extended (12 ferramentas)
  Ferramentas: store_memory, recall_memories, search_memories,
               create_relationship, get_session_briefing, ...

  Pronto para usar memória semântica.
```

Opcionalmente, buscar briefing da sessão:
```
[use a ferramenta get_session_briefing do MemoryGraph aqui]
```

---

## Step 4: Fallback Behavior

Se MemoryGraph não estiver disponível, o agente deve:

1. Registrar que usou flat memory (arquivo log)
2. Continuar normalmente com `~/.claude/projects/*/memory/`
3. Mencionar no final: "Nota: MemoryGraph não disponível — usando flat memory"

**Nunca bloquear a tarefa principal.**

---

## Tools Available (quando HEALTHY)

### Core (9 tools)
| Tool | Descrição |
|------|-----------|
| `store_memory` | Armazenar informação com metadados |
| `recall_memories` | Recuperar memórias por query (fuzzy) |
| `search_memories` | Busca avançada com filtros |
| `create_relationship` | Conectar duas memórias |
| `get_session_briefing` | Resumo do contexto atual |
| `list_memories` | Listar memórias recentes |
| `update_memory` | Atualizar memória existente |
| `delete_memory` | Remover memória obsoleta |
| `get_memory` | Detalhe de uma memória específica |

### Extended (+ 3 tools)
| Tool | Descrição |
|------|-----------|
| `memory_analytics` | Estatísticas do grafo |
| `find_related` | Descobrir conexões semânticas |
| `memory_timeline` | Histórico temporal |

---

## Relationship Types (7 tipos)

O MemoryGraph rastreia 7 categorias de relacionamento:

| Tipo | Quando usar |
|------|-------------|
| `causal` | A causou B |
| `solution` | A resolve problema B |
| `context` | A é contexto de B |
| `learning` | A é aprendizado de B |
| `similarity` | A é similar a B |
| `workflow` | A antecede B no fluxo |
| `quality` | A é qualidade/avaliação de B |

Estes tipos de relação são o que torna o grafo semanticamente rico — vetores simples não capturam isso.

---

## Usage Example

```
# No início de uma task:
memory_graph_suggester()

# Se HEALTHY — buscar contexto relevante:
recall_memories("faqzap bug sessão whatsapp")
# → Retorna memórias relacionadas ao FaqZap com score de relevância

# Armazenar nova memória:
store_memory(
  content="Resolvemos bug de sessão Baileys com restart automático a cada 6h",
  type="solution",
  project="faqzap",
  tags=["whatsapp", "baileys", "session", "bug"]
)
# → ID da memória armazenada

# Criar relação:
create_relationship(
  source_id="memory_abc123",
  target_id="memory_def456",
  relationship_type="solution"
)
```

---

## Integration with Other Skills

Este skill é chamado por:
- `memory-orchestrator` (agent) — no início de cada sessão
- `semantic-search-agent` — antes de buscar
- `memory-audit-validator` — no diagnóstico semanal
- Qualquer agente Claude Code que precisa de contexto persistente

---

## Notes on Architecture

**Por que não HTTP?**
MemoryGraph é stdio-based MCP — Claude Code gerencia o processo. Não há porta localhost. Use `claude mcp list` para verificar status.

**Por que não embutir?**
Skills delegam para o servidor MCP. Atualizar o MemoryGraph = `uv tool upgrade memorygraphMCP`. Nenhuma skill precisa mudar.

**Fallback automático:**
Se MCP não disponível → flat memory (`~/.claude/projects/*/memory/`). Sistema nunca fica sem memória, apenas com memória menos eficiente.

---

## Troubleshooting

| Problema | Diagnóstico | Solução |
|----------|-------------|---------|
| Not Connected | `claude mcp list` | Reiniciar Claude Code |
| command not found | `which memorygraph` | `uv tool install memorygraphMCP` |
| Python error | `python3 --version` | Instalar Python 3.10+ |
| Versão antiga | `memorygraph --version` | `uv tool upgrade memorygraphMCP` |
| DB corrompido | `memorygraph --health` | Verificar `~/.memorygraph/memory.db` |

Diagnóstico completo:
```bash
/Volumes/HDextMacMini/projetos-DEV/claude-improvement/memory-graph/mcp-configs/health-check.sh
```
