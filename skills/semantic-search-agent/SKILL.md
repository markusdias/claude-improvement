---
name: semantic-search-agent
description: Executes intelligent semantic searches in the MemoryGraph. Retrieves memories by concept and relationship, ranks by relevance, filters by project/tag/type. Replaces linear flat-memory search.
version: 0.1.0
author: markusdias
requires_tools: [memorygraph MCP]
tags: [memory, search, semantic, graph, context]
---

# Semantic Search Agent

## Purpose

Substituir busca linear em flat memory (`MEMORY.md`) por busca semântica no MemoryGraph, com:
- Ranking por relevância (não ordem de criação)
- Filtros por projeto, tag, tipo de memória
- Descoberta de relações entre conceitos
- Score de confiança por resultado

**Resultado:** Claude encontra contexto relevante em <5ms em vez de varrer arquivos linearmente.

---

## When to Trigger

Ative este skill quando:
- Precisar de contexto de sessões anteriores
- O usuário fizer referência a algo não na sessão atual
- Antes de sugerir soluções (verificar se já foi resolvido)
- Ao iniciar trabalho em um projeto conhecido (FaqZap, OrchaI, etc.)
- Após armazenar nova memória (buscar relacionadas)

**Não usar quando:**
- Busca simples por nome de arquivo (use Glob/Grep diretamente)
- Busca em código-fonte (use Grep)
- A query é muito genérica (<3 palavras sem contexto)

---

## Step 1: Formular Query Semântica

Antes de buscar, enriquecer a query com contexto:

```
Query original:    "sessão whatsapp"
Query enriquecida: "sessão whatsapp baileys faqzap bug solução"
```

**Regras de enriquecimento:**
1. Adicionar nome do projeto atual se conhecido
2. Adicionar tipo esperado (solução, aprendizado, decisão)
3. Adicionar tecnologias relevantes da stack
4. Manter 4-8 palavras (mais reduz precisão)

---

## Step 2: Executar Busca

### Busca Primária (recall_memories)
```
recall_memories(
  query="sessão whatsapp baileys faqzap bug solução",
  limit=5
)
```
Retorna: lista de memórias rankeadas por relevância com scores.

### Busca por Relação (find_related) — se resultado primário pobre
```
find_related(
  memory_id="id_da_melhor_memoria",
  relationship_types=["solution", "context", "causal"],
  max_depth=2
)
```
Retorna: memórias ligadas via grafo de relações.

### Busca Filtrada (search_memories) — se query muito ampla
```
search_memories(
  query="whatsapp sessão",
  filters={
    "project": "faqzap",
    "type": "solution",
    "tags": ["baileys", "session"]
  },
  limit=10
)
```

---

## Step 3: Interpretar e Ranquear Resultados

### Score de Relevância

| Score | Interpretação | Ação |
|-------|---------------|------|
| >0.85 | Altamente relevante | Usar diretamente |
| 0.60-0.85 | Relevante com ressalvas | Usar + verificar data |
| 0.40-0.60 | Possivelmente relevante | Mencionar mas confirmar |
| <0.40 | Provavelmente irrelevante | Ignorar |

### Filtro de Temporalidade

Memórias antigas podem estar desatualizadas:
- **< 30 dias:** Confiança alta, usar direto
- **30-90 dias:** Mencionar idade ao citar
- **> 90 dias:** Verificar se ainda se aplica antes de usar
- **> 180 dias:** Marcar como "possivelmente obsoleto"

---

## Step 4: Formatar Contexto para Uso

Após filtrar, apresentar assim:

```
Contexto encontrado para "sessão whatsapp":

[Relevância: 92% | FaqZap | 2026-03-15 | tipo: solution]
"Resolvemos crash de sessão Baileys com restart automático a cada 6h
via node-cron. Configurado em SessionManager.ts linha 84."
Relações: → faqzap-whatsapp-config (context), → baileys-v5-upgrade (causal)

[Relevância: 78% | FaqZap | 2026-02-20 | tipo: learning]
"Sessão Baileys invalida após 24h sem mensagem. Manter heartbeat ativo."
```

---

## Step 5: Armazenar Nova Memória (quando relevante)

Após resolver algo novo:

```
store_memory(
  content="[descrição clara do que foi aprendido/resolvido]",
  type="[solution|learning|decision|context|pattern]",
  metadata={
    "project": "[nome-do-projeto]",
    "tags": ["tag1", "tag2"],
    "confidence": 0.9,
    "source": "session-YYYY-MM-DD"
  }
)
```

**Tipos de memória:**
| Tipo | Quando usar |
|------|-------------|
| `solution` | Problema resolvido com solução concreta |
| `learning` | Comportamento aprendido (sistema, lib, padrão) |
| `decision` | Decisão arquitetural tomada (e por quê) |
| `context` | Contexto de projeto (stack, estrutura, convenções) |
| `pattern` | Padrão reutilizável descoberto |
| `warning` | Armadilha ou anti-padrão a evitar |

---

## Step 6: Criar Relações (quando conectar memórias)

```
create_relationship(
  source_id="nova_memoria_id",
  target_id="memoria_relacionada_id",
  relationship_type="solution"  # causal|solution|context|learning|similarity|workflow|quality
)
```

**Quando criar relação:**
- Nova solução resolve problema documentado → tipo `solution`
- Aprendizado causado por um bug anterior → tipo `causal`
- Duas decisões do mesmo projeto → tipo `context`
- Mesmo padrão em projetos diferentes → tipo `similarity`

---

## Exemplos de Uso

### Exemplo 1: Início de Sessão FaqZap

```
Input: "Vou trabalhar no FaqZap hoje"

1. recall_memories("faqzap contexto stack decisões recentes", limit=5)

Output para Claude:
  → FaqZap usa WhatsApp + Baileys + SQLite + Next.js
  → Porta local: 3003 (admin: admin/FaqZap2026)
  → Decisão pendente: migrar sessões para Redis (ainda em análise)
  → Bug aberto: timeout de sessão após 24h inatividade
```

### Exemplo 2: Bug Recorrente

```
Input: "Sessão Baileys caindo de novo"

1. recall_memories("baileys sessão crash solução", limit=5)
2. find_related(melhor_resultado.id, ["solution", "causal"])

Output:
  → Solução anterior: restart automático a cada 6h (2026-03-15)
  → Causa encontrada: heartbeat não estava ativo (2026-02-20)
  → Aviso: Baileys v5 quebra API de sessão (2026-01-10)

Ação sugerida: verificar se heartbeat está configurado + versão Baileys
```

### Exemplo 3: Decisão de Arquitetura

```
Input: "Devo usar Redis ou SQLite para sessões?"

1. search_memories("redis sqlite decisão sessão", filters={"type": "decision"})

Output:
  → Decisão em análise (2026-04-01): FaqZap avalia Redis para escalabilidade
  → Contexto: SQLite funciona até 100 usuários simultâneos
  → Padrão observado: OrchaI usa Redis, FaqZap usa SQLite por simplicidade

Conclusão: Decisão não tomada, contexto disponível para análise
```

---

## Performance Targets

| Métrica | Target | Como Medir |
|---------|--------|-----------|
| **Search latency** | <5ms | `memorygraph --health-json` |
| **Precision** | >85% relevance at top-3 | Manual spot check |
| **Token overhead** | <30 tokens/search | Compare vs flat memory |
| **Coverage** | >70% queries find result | Track misses |

---

## Integração com Outros Skills

**Chamado por:**
- `memory-orchestrator` (agent) — em todas as sessões
- Qualquer agente ou workflow ativo — antes de planejar tasks

**Chama:**
- `memory-graph-suggester` — verifica se MCP está disponível
- `memory-audit-validator` — reporta misses para análise

---

## Fallback: Sem MemoryGraph

Se MCP não disponível, degradar graciosamente:

```
1. Tentar: claude mcp list | grep memorygraph → não encontrado
2. Fallback: grep ~/.claude/projects/*/memory/MEMORY.md para keywords
3. Reportar: "Usando flat memory (MemoryGraph offline)"
4. Continuar: não bloquear a tarefa
```

---

## Troubleshooting

| Problema | Diagnóstico | Solução |
|----------|-------------|---------|
| Nenhum resultado | Query muito específica | Ampliar query |
| Resultados irrelevantes | Query muito genérica | Adicionar projeto/contexto |
| Score muito baixo | Memória não existe | Criar após resolver |
| MCP timeout | Servidor sobrecarregado | Verificar health check |
| Resultados antigos | Decay não configurado | memory-audit-validator |
