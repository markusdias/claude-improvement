# Handoff — Qualidade do Wiki

**Data:** 2026-04-13  
**Commit atual:** c75a83b  
**Prioridade:** ALTA — wiki gerado tem problemas sérios de qualidade

---

## Estado do Sistema (o que funciona)

```
bootstrap_project(project_path)
  1. Extrai: git + docs + config → 48 memories
  2. Deduplica + cria relacionamentos
  3. Gera wiki/*.md  → Obsidian (PROBLEMA DE QUALIDADE aqui)
  4. Importa para memory.db → MCP (funcionando ✅)

sync_project(project_path)
  → detecta novos commits, ingest incremental (funcionando ✅)
  → ⚠️ ainda não chama import_to_memorygraph()
```

**Arquivos principais:**
- `mcp-server/bootstrap_project.py` — orquestrador + `import_to_memorygraph()`
- `mcp-server/ingest_engine.py` — GitAnalyzer, DocsAnalyzer, CodeSignalAnalyzer
- `mcp-server/wiki_generator.py` — onde estão os problemas de qualidade
- `mcp-server/utils.py` — helpers + state management

**Wiki do FaqZap (projeto de teste):** `/Volumes/HDextMacMini/projetos-DEV/faqzap/wiki/`

---

## Problemas de Qualidade do Wiki (leia cada um com atenção)

### Problema 1 — `concepts/general.md` absorve 40% das memories

**O que acontece:**  
19 de 48 memories caem em `general` porque o classificador de domínio não identificou a categoria. Isso é uma gaveta de lixo que o Claude Code não consegue usar.

**Causa:** `_group_by_domain()` em `wiki_generator.py` (linha ~303) — usa a primeira tag que não seja `['git', 'readme', 'documentation', 'general', 'docs']`. Commits sem tags de domínio específico vão para `general`.

**Raiz real:** O `GitAnalyzer._extract_domains()` em `ingest_engine.py` não está identificando domínios bem o suficiente. Muitos commits ficam com tags genéricas.

**O que precisa:** Melhorar `_extract_domains()` para detectar mais padrões do FaqZap (whatsapp, baileys, openrouter, prisma, nextjs, etc.) ou usar o conteúdo do commit para inferir domínio quando nenhuma keyword é encontrada.

---

### Problema 2 — Síntese boilerplate idêntica em todos os conceitos

**O que acontece:**  
Todos os `concepts/*.md` têm o mesmo texto:
> *"Api encompasses key decisions and patterns from the project's codebase. The domain includes 5 high-confidence memories covering architectural decisions, implementation patterns, and lessons learned."*

Isso é gerado por `_synthesize_domain()` em `wiki_generator.py` (linha ~351). O texto é hardcoded com variáveis que não capturam nada específico do projeto.

**O que precisa:** `_synthesize_domain()` deve gerar texto baseado nos títulos reais das top memories do domínio — não texto genérico. Exemplo do que deveria gerar para `api`:

> *"Api covers 5 memories including model updates (OpenRouter IDs abril 2026), drag-and-drop ordering, and LLM context history expansion."*

---

### Problema 3 — `warnings/issues.md` diz "No warnings detected"

**O que acontece:**  
O arquivo diz que não há warnings, mas os commits mostram claramente: bugs críticos (registerSendMessageFn, anti-alucinação), vulnerabilidades de segurança corrigidas, regressões detectadas.

**Causa:** O `CodeSignalAnalyzer._extract_code_annotations()` em `ingest_engine.py` (linha ~461) está vazio — retorna `[]`. Nunca foi implementado.

**Mais importante:** Os próprios commits `fix:` já são warnings. Um commit `fix: registerSendMessageFn ausente em connectWhatsAppService (bug critico)` deveria virar um warning no wiki. A lógica de typing no `GitAnalyzer` mapeia `fix → pattern`, mas deveria mapear `fix:` com keywords críticas → `warning`.

**O que precisa:** No `GitAnalyzer._parse_commit()`, detectar fix commits com palavras como `critico`, `bug`, `vulnerabilidade`, `segurança`, `regressão` e tipá-los como `warning` em vez de `pattern`.

---

### Problema 4 — `entities/tech-stack.md` lista deps sem contexto

**O que acontece:**  
```
Key dependencies: @dnd-kit/core, @prisma/client, @whiskeysockets/baileys...
```
Uma lista bruta de 20 pacotes. O Claude Code não consegue inferir nada útil disso.

**O que precisa:** Mapear pacotes conhecidos para descrições funcionais. Exemplos:
- `@whiskeysockets/baileys` → "WhatsApp Web integration (bot connection)"
- `@prisma/client` → "ORM for SQLite database"
- `@tanstack/react-query` → "Server state management (API calls)"
- `next` → "Next.js 15 (web admin panel)"

Isso pode ser um dicionário estático em `CodeSignalAnalyzer` para os pacotes mais comuns, com fallback para o nome do pacote quando desconhecido.

---

### Problema 5 — Domínios espúrios: `readme`, `documentation`, `rules`

**O que acontece:**  
`concepts/readme.md`, `concepts/documentation.md`, `concepts/rules.md` são criados porque as memories de docs têm tags de fonte (`readme`, `docs`) em vez de domínio do projeto.

**Causa:** `DocsAnalyzer` em `ingest_engine.py` define `source='readme'` e adiciona como tag. O `_group_by_domain()` não filtra tags de fonte adequadamente.

**O que precisa:** Expandir a lista de tags excluídas em `_group_by_domain()` para incluir `readme`, `docs`, `config`, `documentation`. Memories de docs sem domínio identificado devem cair no domínio derivado do conteúdo, não da fonte.

---

### Problema 6 — Duplicação: deploy + deployment

**O que acontece:**  
`concepts/deploy.md` e `concepts/deployment.md` existem separados. São o mesmo conceito.

**Causa:** Tags `deploy` e `deployment` são tratadas como domínios diferentes.

**O que precisa:** Normalizar tags similares antes de agrupar. Adicionar um step de normalização em `_group_by_domain()`: `deployment → deploy`, `db → database`, `auth → auth`, etc.

---

## O que NÃO fazer

- **Não adicionar mais extratores** (P2 Code Annotations, P3 Performance) até a qualidade do wiki estar boa
- **Não inventar modelo mental** — a skill decide automaticamente para cada projeto
- **Não criar documentação de estratégia separada** — o código deve ser autoexplicativo

---

## Prioridade de Correção

1. **[CRÍTICO]** Problema 1 — `general` bucket (afeta 40% das memories)
2. **[ALTO]** Problema 2 — síntese boilerplate (wiki inútil para Claude Code)
3. **[ALTO]** Problema 3 — warnings vazios (perde informação valiosa dos commits)
4. **[MÉDIO]** Problema 4 — tech stack sem contexto
5. **[BAIXO]** Problemas 5 e 6 — domínios espúrios e duplicação

---

## Como Validar

Após cada correção, rodar:
```bash
python3 mcp-server/tests/test_bootstrap_integration.py
```

E inspecionar visualmente o wiki gerado:
```
/Volumes/HDextMacMini/projetos-DEV/faqzap/wiki/
```

**Critério de qualidade mínima:**
- `concepts/general.md` deve ter ≤5 memories (não 19)
- Cada `concepts/{domain}.md` deve ter síntese específica do projeto, não boilerplate
- `warnings/issues.md` deve listar ≥3 bugs críticos reais extraídos dos commits
- `entities/tech-stack.md` deve ter descrições funcionais, não lista bruta
- Zero domínios espúrios (`readme`, `documentation`, `rules`)

---

## Pendências Adicionais (não prioritárias agora)

- `sync_project()` não chama `import_to_memorygraph()` após ingest incremental — precisa ser adicionado em `bootstrap_project.py` na função `sync_project()`, logo após a deduplicação
- Testes de qualidade do wiki (validar que `general` < 5, warnings > 0) ainda não existem
