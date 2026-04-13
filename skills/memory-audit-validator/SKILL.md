---
name: memory-audit-validator
description: Monitors memory graph health, detects stale/duplicate/low-quality memories, generates weekly reports, and suggests cleanup actions. Keeps the graph efficient over time.
version: 0.1.0
author: markusdias
requires_tools: [memorygraph MCP, Bash]
tags: [memory, audit, quality, maintenance, monitoring]
---

# Memory Audit Validator

## Purpose

Manter o grafo de memória saudável ao longo do tempo:
- Detectar memórias obsoletas (decaimento temporal)
- Identificar duplicatas e consolidar
- Medir qualidade das queries (misses, hits)
- Gerar relatórios para sprint review (toda sexta)
- Sugerir ações de limpeza (nunca deletar sem permissão)

**Sem auditoria, grafos crescem sem controle e perdem eficiência.**

---

## When to Trigger

Ative este skill quando:
- **Automático:** Toda sexta-feira (Sprint Review ceremony)
- **Manual:** `memory-audit-validator` no chat
- **Gatilho:** Health check retornar score <80%
- **Gatilho:** Busca retornar consistentemente 0 resultados
- **Gatilho:** Banco de dados crescer >10MB

---

## Fase 1: Coletar Métricas

### 1.1 Status do Banco

```bash
# Tamanho do banco
ls -lh ~/.memorygraph/memory.db 2>/dev/null

# Configuração atual
memorygraph --show-config
memorygraph --health-json
```

### 1.2 Estatísticas do Grafo

```
memory_analytics()
```

Retorna:
- Total de memórias
- Distribuição por tipo (solution, learning, decision...)
- Distribuição por projeto
- Densidade de relações (memórias conectadas vs isoladas)
- Memórias sem relações (candidatas a limpeza)

---

## Fase 2: Detectar Problemas

### 2.1 Memórias Obsoletas (Decaimento Temporal)

```
list_memories(
  sort_by="created_at",
  order="asc",
  limit=50
)
```

**Critérios de obsolescência:**

| Tipo de Memória | Limite de Validade | Ação |
|-----------------|-------------------|------|
| `solution` | 6 meses | Verificar se ainda aplicável |
| `learning` | 12 meses | Verificar se tecnologia mudou |
| `decision` | 18 meses | Verificar se decisão foi revisada |
| `context` | 3 meses | Contexto de projeto muda rápido |
| `warning` | 12 meses | Armadilhas podem ser corrigidas |
| `pattern` | 24 meses | Padrões são mais estáveis |

### 2.2 Memórias Duplicatas

Buscar clusters semelhantes:
```
search_memories(query="[termo comum]", limit=20)
```

**Sinais de duplicata:**
- Scores >0.95 entre duas memórias
- Mesmo conteúdo com datas diferentes
- Mesmo problema resolvido duas vezes sem `solution` → link

### 2.3 Memórias Isoladas (sem relações)

```
memory_analytics()
# → campo: isolated_memories: [lista de IDs]
```

Memórias sem relações são menos descobríveis no grafo.

### 2.4 Projetos sem Contexto

Verificar se projetos ativos têm memórias de `context`:
```
search_memories(query="faqzap", filters={"type": "context"})
search_memories(query="orchai", filters={"type": "context"})
```

---

## Fase 3: Gerar Relatório

Formato padrão do relatório semanal:

```
╔═══════════════════════════════════════════════════════╗
║        MEMORY AUDIT REPORT — Semana XX/2026          ║
╠═══════════════════════════════════════════════════════╣
║ Data: YYYY-MM-DD      Sprint: X/4                    ║
╚═══════════════════════════════════════════════════════╝

MÉTRICAS GERAIS
───────────────
  Total de memórias:   XX
  Por tipo:
    solution:    XX (XX%)
    learning:    XX (XX%)
    decision:    XX (XX%)
    context:     XX (XX%)
    warning:     XX (XX%)
    pattern:     XX (XX%)
  Por projeto:
    faqzap:      XX memórias
    orchai:      XX memórias
    global:      XX memórias
  Relações:      XX
  Densidade:     X.X rel/memória
  DB Size:       XXX KB

QUALIDADE
─────────
  ✅ BOAS (score > 0.8):   XX
  ⚠  MÉDIAS (0.6-0.8):    XX
  ❌ FRACAS (< 0.6):       XX

PROBLEMAS DETECTADOS
────────────────────
  Obsoletas (>6 meses solution):   X
  Possíveis duplicatas:             X
  Isoladas (sem relações):          X
  Sem contexto de projeto:          X

AÇÕES SUGERIDAS
───────────────
  1. [DELETAR] "memória X" — duplicata de "memória Y"
     Comando: delete_memory(id="xxx")
  
  2. [ATUALIZAR] "decisão Z" — tomada em 2025-10, pode ter mudado
     Verificar e atualizar se necessário
  
  3. [CONECTAR] "solução A" e "problema B" sem link
     Comando: create_relationship(source="aaa", target="bbb", type="solution")
  
  4. [CRIAR] Projeto OrchaI sem memória de contexto
     Sugestão: store_memory(content="OrchaI é...", type="context", project="orchai")

TENDÊNCIA
─────────
  Últimas 4 semanas: +X memórias/semana
  Projeção 12 meses: XXX memórias (~XX KB)
  Status: SUSTENTÁVEL / ATENÇÃO / CRÍTICO

SAÚDE GERAL: XX/100 — ✅ BOM / ⚠ ATENÇÃO / ❌ CRÍTICO
```

---

## Fase 4: Executar Ações Aprovadas

**IMPORTANTE: Nunca deletar sem confirmação explícita.**

Apresentar lista de ações sugeridas. Aguardar aprovação:

```
Auditoria identificou 3 ações. Executar?

1. CONECTAR "solução Baileys" → "bug sessão FaqZap" (tipo: solution)
   [s] Sim  [n] Não  [d] Detalhes

2. DELETAR "memória duplicada" (duplica ID abc123)
   ⚠️  IRREVERSÍVEL — confirmar? [deletar] / [n]

3. ATUALIZAR tag na "decisão SQLite" (adicionar tag: faqzap)
   [s] Sim  [n] Não
```

Para cada `s`, executar o comando MCP correspondente.

---

## Métricas de Saúde do Grafo

### Score de Saúde (0-100)

| Componente | Peso | Critério |
|-----------|------|---------|
| % memórias com relações | 30% | >80% = 30pts, <50% = 0pts |
| Memórias obsoletas | 25% | 0 obsoletas = 25pts |
| Duplicatas detectadas | 20% | 0 duplicatas = 20pts |
| Cobertura por projeto | 15% | Todos projetos com context = 15pts |
| DB size trend | 10% | Growth <1KB/semana = 10pts |

**Score final:**
- 85-100: SAUDÁVEL — nenhuma ação necessária
- 60-84: ATENÇÃO — ações sugeridas esta semana
- <60: CRÍTICO — escalation para revisão manual

---

## Automação: Script Semanal

O `scripts/weekly-report.sh` já integra parte desta auditoria.

Para auditoria completa (via MCP):
```bash
# Executar toda sexta
./scripts/memory-audit.sh
```

Este script (a criar) executa todas as Fases 1-3 e salva em:
```
reports/audit-YYYY-MM-DD.md
```

---

## Integração com memory-orchestrator

O agent `memory-orchestrator` chama este skill:
- **Automaticamente:** Toda sexta (via trigger semanal)
- **On-demand:** Quando search_agent reporta >3 misses seguidos
- **On health-check:** Quando health score cai abaixo de 80%

---

## Troubleshooting

| Problema | Diagnóstico | Solução |
|----------|-------------|---------|
| DB muito grande | `ls -lh ~/.memorygraph/` | Rodar auditoria completa |
| Muitos misses | Analytics mostra poucas memórias | Criar memórias de contexto |
| Duplicatas crescendo | search retorna resultados >0.95 | Consolidar e deletar duplicatas |
| Score caindo | Muitas memórias obsoletas | Atualizar ou deletar antigas |

---

## Frequência Recomendada

| Ação | Frequência | Executor |
|------|-----------|---------|
| Health check rápido | Diário (início sessão) | memory-graph-suggester |
| Audit report | Semanal (sexta) | Este skill + weekly-report.sh |
| Deep audit + cleanup | Mensal | Este skill (manual approval) |
| Full graph review | Trimestral | Você + métricas históricas |
