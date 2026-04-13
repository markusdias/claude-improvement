---
name: memory-orchestrator
description: Central coordinator for the claude-improvement memory system. Manages session context loading, routes searches, coordinates memory storage, and triggers weekly audits. Entry point for all memory operations.
version: 0.1.0
author: markusdias
skills: [memory-graph-suggester, semantic-search-agent, memory-audit-validator]
tags: [memory, orchestrator, session, context, coordination]
---

# Memory Orchestrator Agent

## Purpose

Ponto central de coordenação do sistema de memória. Decide QUANDO e COMO usar cada skill de memória, sem sobrecarregar o contexto com operações desnecessárias.

**Filosofia:** Memória deve ser invisible — enriquecer sem atrapalhar.

---

## Quando Este Agent é Ativado

### Automático (no início de cada sessão Claude Code)
```
1. Detectar projeto atual (working directory)
2. Carregar contexto relevante (semantic search)
3. Reportar brevemente o que foi carregado
4. Aguardar tarefa do usuário
```

### Manual
```
# Carregar contexto de projeto específico
memory-orchestrator --load-context faqzap

# Armazenar decisão desta sessão
memory-orchestrator --store-decision "decidimos usar Redis para sessões"

# Trigger auditoria
memory-orchestrator --audit

# Status
memory-orchestrator --status
```

---

## Fluxo Principal: Session Start

```
INÍCIO DE SESSÃO
│
├─ 1. HEALTH CHECK
│   ├─ Chamar: memory-graph-suggester
│   ├─ Se NOT_INSTALLED → sugerir + usar flat memory (continuar)
│   ├─ Se DEGRADED → diagnosticar + tentar reconectar
│   └─ Se HEALTHY → continuar
│
├─ 2. DETECT CONTEXT
│   ├─ Detectar: working directory → nome do projeto
│   ├─ Detectar: arquivos abertos → tecnologias ativas
│   └─ Detectar: mensagem do usuário → intent keywords
│
├─ 3. LOAD CONTEXT (se HEALTHY)
│   ├─ Chamar: semantic-search-agent
│   ├─ Query: "[projeto] contexto stack decisões recentes"
│   ├─ Filtrar: relevância > 0.7, últimos 90 dias prioritário
│   └─ Limite: máx 5 memórias (token budget)
│
├─ 4. BRIEF REPORT (se contexto encontrado)
│   └─ "Contexto carregado: X memórias relevantes para [projeto]"
│       [lista resumida, 1 linha por memória]
│
└─ 5. PRONTO
    └─ Session context enriched — awaiting user task
```

---

## Fluxo: Task Execution

Durante execução de uma tarefa:

```
TAREFA RECEBIDA
│
├─ ANTES de responder
│   ├─ Vale buscar contexto adicional?
│   │   ├─ sim: query menciona algo não na sessão atual
│   │   ├─ sim: decisão/padrão que pode já existir
│   │   └─ não: tarefa puramente técnica/nova
│   └─ Se sim → semantic-search-agent (query específica)
│
├─ DURANTE execução
│   └─ Acumular: o que foi aprendido/decidido nesta tarefa
│
└─ APÓS concluir
    ├─ Armazenar? (decisão sim/não)
    │   ├─ sim: nova solução, padrão, decisão, aprendizado
    │   └─ não: tarefa rotineira, refactor simples
    └─ Se sim → store_memory + create_relationship(s)
```

---

## Fluxo: Session End

```
SESSÃO ENCERRANDO
│
├─ 1. CONSOLIDAR
│   └─ Listar: o que foi aprendido nesta sessão
│
├─ 2. ARMAZENAR (se há novidades)
│   ├─ Para cada item aprendido/decidido:
│   │   store_memory(content, type, project, tags)
│   ├─ Para cada relação identificada:
│   │   create_relationship(source, target, type)
│   └─ Confirmar: "X memórias armazenadas"
│
└─ 3. SEXTA-FEIRA (Sprint Review)
    └─ Se hoje é sexta → memory-audit-validator (relatório semanal)
```

---

## Decision Logic: Quando Armazenar

**ARMAZENAR quando:**
- Bug resolvido com solução não-óbvia
- Decisão arquitetural tomada (e justificativa)
- Comportamento de sistema descoberto (lib, API, config)
- Padrão reutilizável identificado
- Armadilha ou anti-padrão encontrado
- Contexto de projeto novo ou atualizado

**NÃO ARMAZENAR quando:**
- Tarefa rotineira (CRUD simples, formatação)
- Informação já documentada em código/docs
- Fato trivial sem implicações futuras
- Tarefa de uma única sessão sem recorrência

---

## Decision Logic: Token Budget

Cada operação de memória tem custo. Orquestrar para não exceder:

| Operação | Custo estimado | Limite |
|----------|----------------|--------|
| Session briefing | ~30 tokens | 1x por sessão |
| Semantic search | ~20 tokens | Máx 3x por sessão |
| Store memory | ~15 tokens | Máx 5x por sessão |
| Create relationship | ~10 tokens | Máx 8x por sessão |
| Audit report | ~100 tokens | 1x por semana |

**Total máximo por sessão:** ~250 tokens (vs. flat memory: ~1500+ tokens)

---

## Integração com Qualquer Workflow (Agnóstico)

Funciona com qualquer ferramenta de gerenciamento de tasks — sem dependência de framework específico:

```
ANTES de iniciar uma tarefa/fase:
  memory-orchestrator → load_context(project, goals)
  → inject relevant memories into task prompt

DURANTE execução:
  Se decisão tomada → store_memory(decision, type="decision")

APÓS tarefa concluída:
  memory-orchestrator → store_memory(lessons, type="learning")
  → create_relationships(new_memories, related_existing)
```

**Compatível com:** Claude Code nativo, qualquer agente MCP, scripts shell, CI/CD.
Sem dependência de frameworks externos. Leva para qualquer máquina com Claude Code + MCP.

---

## Integração com FaqZap

```
Session start (FaqZap):
  → recall_memories("faqzap stack whatsapp baileys", limit=5)
  → Injetar: porta local, credenciais admin, decisões pendentes, bugs abertos

Durante debug:
  → recall_memories("faqzap {erro_atual}", limit=3)
  → Se solução encontrada: store_memory(type="solution", project="faqzap")
```

---

## Integração com OrchaI

```
Session start (OrchaI):
  → recall_memories("orchai arquitetura agentes decisões", limit=5)
  → Injetar: estrutura atual, modelos em uso, decisões de design

Durante planning:
  → recall_memories("orchai {feature_name}", limit=3)
  → Verificar padrões de sessões anteriores
```

---

## Status e Diagnóstico

```
memory-orchestrator --status

Output:
╔══════════════════════════════════════════╗
║     MEMORY ORCHESTRATOR STATUS           ║
╠══════════════════════════════════════════╣
║  MCP:          ✓ Connected (memorygraph) ║
║  DB:           SQLite (1.2 MB)           ║
║  Memories:     47 total                  ║
║  Session:      FaqZap (context loaded)   ║
║  Last Audit:   2026-04-13                ║
║  Next Audit:   2026-04-18 (sexta)        ║
╚══════════════════════════════════════════╝
```

---

## Configuração Avançada

### Ajustar Token Budget
Editar seção Token Budget e alterar limites por caso de uso.

### Adicionar Novo Projeto
1. Criar memória de contexto: `store_memory(type="context", project="novo-projeto")`
2. Adicionar ao fluxo de detecção (Step 2 do Session Start)
3. Testar: `memory-orchestrator --load-context novo-projeto`

### Desativar Temporariamente
```
memory-orchestrator --disable
# Sessão continua com flat memory
# Re-ativar: memory-orchestrator --enable
```

---

## Troubleshooting

| Problema | Diagnóstico | Solução |
|----------|-------------|---------|
| Sem contexto na sessão | MCP offline | memory-graph-suggester |
| Contexto irrelevante | Search muito amplo | Ajustar query de session start |
| Token budget excedido | Muitas buscas | Reduzir limite de buscas |
| Memórias não persistem | DB write error | `memorygraph --health` |
| Audit não roda | Script sem permissão | `chmod +x scripts/weekly-report.sh` |

---

## Métricas de Sucesso

| Métrica | Target | Medição |
|---------|--------|---------|
| **Context hit rate** | >70% sessões com contexto relevante | Log de sessões |
| **Token overhead** | <250 tokens/sessão | Comparar antes/depois |
| **Memory precision** | >80% resultados relevantes | Spot check semanal |
| **Storage rate** | >1 memória útil/sessão produtiva | Audit semanal |
| **Graph health** | >85/100 | memory-audit-validator |
