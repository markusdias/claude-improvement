# Handoff para Sprint 3 — Memory Graph

**Data:** 2026-04-13  
**Status Anterior:** Sprint 2 ✅ COMPLETO  
**Próximo:** Sprint 3 — Live Sync + Code Annotations + Performance  

---

## 🎯 O que foi feito em Sprint 2

### Bugs Críticos Fixados (P0)
✅ `save_wiki=True` agora gera wiki automaticamente  
✅ Tech-stack parsing para monorepos (apps/*, packages/*)  
✅ Warnings/issues.md sempre gerado  

### Concept Pages Enriquecidas (P1)
✅ Narrativas por domínio (síntese 1-2 parágrafos)  
✅ Top 5 memories com content preview (300 chars)  
✅ Backlinks reais baseados em tag overlap  
✅ Stats: decision/pattern breakdown  

### Relationship Quality (P2)
✅ IDs estáveis (hashlib em vez de title[:20])  
✅ Tipos seletivos (73 vs 745)  
✅ Suporte para learning/similarity/causal  

### Validação
✅ Testes integração passando  
✅ Wiki gerada com sucesso em FaqZap  
✅ Documento: `SPRINT_2_VALIDATION.md`  
✅ Commit: `229f9df`  

---

## 📋 Sprint 3 — Próximas Prioridades

### P1: Live Sync (Detecção Automática de Commits)
**Objetivo:** Wiki se atualiza automaticamente quando novos commits chegam

**Arquivo:** `mcp-server/bootstrap_project.py`  
**Função:** Criar nova função `sync_project()` que:
1. Detecta novos commits desde último bootstrap (via git tag ou timestamp)
2. Executa ingest apenas nos commits novos
3. Faz dedup + relate com memories existentes
4. Gera wiki incrementalmente (não regenera tudo)
5. Retorna "diff" — o que mudou

**Padrão:** 
```python
def sync_project(project_path, last_bootstrap_timestamp=None):
    # Get new commits since last bootstrap
    # Ingest apenas os novos
    # Merge com memories existentes
    # Return: {'new_memories': [], 'updated_concepts': [], 'new_relationships': []}
```

**Teste:** Roda bootstrap no FaqZap, depois faz um novo commit, roda sync, verifica se wiki foi atualizado incrementalmente

---

### P2: Code Annotations Extraction
**Objetivo:** Extrair TODOs, FIXMEs, DEPRECATED, FIXME comentários do código

**Arquivo:** `mcp-server/ingest_engine.py`  
**Função:** `CodeSignalAnalyzer._extract_code_annotations()`

**Implementação:**
```python
def _extract_code_annotations(self) -> List[Memory]:
    """Extract TODOs, FIXMEs from code (grep-based, fast)"""
    memories = []
    
    patterns = {
        'TODO': ('context', 0.6),
        'FIXME': ('warning', 0.7),
        'HACK': ('warning', 0.65),
        'XXX': ('context', 0.55),
        'DEPRECATED': ('warning', 0.8)
    }
    
    for pattern, (mem_type, confidence) in patterns.items():
        # grep -r "TODO:" --include="*.js" --include="*.ts" --include="*.py"
        # Parse results, create memories
        # Each TODO = 1 memory with file:line context
    
    return memories
```

**Desafio:** Evitar timeout em monorepos — usar timeout 30s, skip node_modules, limite 100 TODOs

---

### P3: Performance — ThreadPool + Caching
**Objetivo:** Suportar 1000+ memory projects, acelerar bootstrap

**Arquivo:** `mcp-server/ingest_engine.py`  
**Mudanças:**

1. **ThreadPoolExecutor para 3 analyzers:**
```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=3) as executor:
    git_future = executor.submit(git_analyzer.analyze)
    docs_future = executor.submit(docs_analyzer.analyze)
    code_future = executor.submit(code_analyzer.analyze)
    
    git_memories = git_future.result()
    docs_memories = docs_future.result()
    code_memories = code_future.result()
```

2. **Cache de git log:**
   - Salvar hash de commits em `~/.cache/memory-graph/{project_id}.json`
   - Próximo bootstrap: ler do cache, só processar commits não-cached
   - Invalida cache se houver rebase

3. **Markdown parsing semântico:**
   - DocsAnalyzer: parsear ## headers
   - Extrair até 3 seções mais relevantes (não truncar linearmente)

**Resultado alvo:** 
- Bootstrap 1000+ memories em <5s (vs 30s+ hoje)
- Incremental sync <1s

---

## 🔧 Próximas Sessões — Checklist

### Sessão N+1 (Start Sprint 3)
- [ ] Ler este arquivo (HANDOFF_SPRINT_3.md)
- [ ] Entrar em plan mode para Sprint 3
- [ ] Explorar codebase atual (mudanças de Sprint 2)
- [ ] Começar com P1 (Live Sync) ou P2 (Code Annotations)?
- [ ] Rodar testes após cada mudança

### Commits Esperados
```
feat: Live Sync — incremental bootstrap
feat: Code Annotations — TODO/FIXME extraction  
feat: Performance — ThreadPool + caching
feat: Markdown parsing — semantic section extraction
```

### Testes
```bash
python3 mcp-server/tests/test_bootstrap_integration.py
python3 mcp-server/tests/test_sync_incremental.py  (novo)
python3 mcp-server/tests/test_performance.py (novo)
```

---

## 📍 Estado Atual do Codebase

### Estrutura
```
mcp-server/
├── bootstrap_project.py     (224 linhas, refactor pronto)
├── ingest_engine.py         (539 linhas, precisa ThreadPool)
├── wiki_generator.py        (380 linhas, ESTÁVEL)
├── utils.py                 (100 linhas, sim helpers)
└── tests/
    └── test_bootstrap_integration.py (todos passando ✅)
```

### O que está Stable (não mexer)
✅ `wiki_generator.py` — Concept synthesis pronto  
✅ `bootstrap_project.py` — WikiGenerator integrado  
✅ Relationship inference — Seletivo e rigoroso  

### O que precisa de Trabalho
⚠️ `ingest_engine.py` — Sem ThreadPool, sem caching, código annotations vazio  
⚠️ Sync incremental — Não existe ainda  
⚠️ Performance — Bom para 100 memories, ruim para 1000+  

---

## 🧠 Contexto para Próxima Sessão

### Padrão Karpathy (já implementado)
```
✅ Raw sources (Git, Docs, Config)
✅ Compilation (Dedup, Synthesis, Relationships)
✅ Wiki (Markdown + Obsidian)
🔄 Phase 3: Q&A (Claude API queries)
```

### FaqZap Test Results (Sprint 2)
- 48 memories: 43 git + 3 docs + 2 config
- 73 relacionamentos (context type)
- 18 arquivos wiki gerados
- Concept pages: 50+ linhas com content real
- Tech-stack: 20+ deps encontradas
- Warnings: sempre gerado

### Key Files to Reference
- `SPRINT_2_VALIDATION.md` — Comparação antes/depois
- `docs/MCP_BOOTSTRAP_SPEC.md` — API contract
- `PHASE_2_ROADMAP.md` — Timeline overall
- `examples/bootstrap_example.md` — FaqZap demo output

---

## 💡 Dicas para Próxima Sessão

1. **Live Sync é a maior feature P1** — Pense em como manter memories existentes + adicionar novas sem regenerar tudo

2. **Code annotations tem complexidade alta** — Timeout é real (monorepos grandes). Começa com grep simples, expande depois

3. **Performance com ThreadPool é straightforward** — Maior ganho vem de caching de git log, não paralelismo dos 3 analyzers

4. **Tests são seus amigos** — Cada change, roda `test_bootstrap_integration.py` para validar

5. **FaqZap é seu test subject** — Roda bootstrap lá para validar real-world behavior

---

## 📞 Handoff Complete

**Status:** Ready para próxima sessão  
**Commit anterior:** 229f9df  
**Próxima ação:** Iniciar Sprint 3, começar com Live Sync ou Code Annotations

Boa sorte! 🚀
