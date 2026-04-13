# Handoff — Integração Ativa: o sistema precisa fechar o loop

**Data:** 2026-04-13  
**Commit atual:** 2752a85  
**Projeto:** memory-graph (o produto). FaqZap = cobaia de validação.

---

## Enquadramento correto

Este projeto **não é sobre o FaqZap**. É sobre um sistema de memória semântica que funciona para **qualquer projeto**. O FaqZap é só a cobaia — o lugar onde rodamos `bootstrap_project('/path/faqzap')` e verificamos se a saída é útil.

Toda correção vai em:
```
mcp-server/bootstrap_project.py
mcp-server/ingest_engine.py
mcp-server/wiki_generator.py
~/.claude/hooks/          ← scripts globais, não por projeto
~/.claude/settings.json   ← configuração global do Claude Code
skills/                   ← skills do sistema memory-graph
```

**Nunca em:** `/Volumes/HDextMacMini/projetos-DEV/faqzap/` (exceto para validar que o output ficou bom)

---

## Estado atual do pipeline

```
bootstrap_project(project_path)          ← entry point
  ├── GitAnalyzer.analyze()              ✅ qualidade OK (corrigido hoje)
  ├── DocsAnalyzer.analyze()             ✅ funciona
  ├── CodeSignalAnalyzer.analyze()       ✅ tech-stack com descrições (corrigido hoje)
  ├── BootstrapCompiler.deduplicate()    ✅ funciona
  ├── WikiGenerator.generate()          ✅ qualidade OK (corrigido hoje)
  ├── WikiGenerator.save_to_disk()      ✅ salva em project/wiki/
  └── import_to_memorygraph()           ✅ importa para memory.db

sync_project(project_path)
  ├── detecta novos commits              ✅ funciona
  ├── ingest incremental                 ✅ funciona
  └── import_to_memorygraph()           ❌ NÃO É CHAMADO (pendência do Sprint 3)
```

**O que o sistema entrega hoje:** wiki de qualidade + memorygraph populado.  
**O que o sistema NÃO entrega:** qualquer mecanismo para que Claude Code USE esse conhecimento.

---

## Os 5 gaps do sistema (não do FaqZap)

---

### Gap 1 — bootstrap_project não atualiza o CLAUDE.md do projeto alvo
**Impacto: CRÍTICO | Esforço: 1h**

**Problema no sistema:**  
Quando `bootstrap_project('/path/qualquer-projeto')` roda, ele gera um wiki excelente. Mas não escreve **nenhuma instrução** no `CLAUDE.md` do projeto alvo dizendo que o wiki existe. Resultado: Claude Code nunca lê o wiki. O output do sistema é invisível.

**O que o sistema precisa fazer:**

Adicionar função `_inject_wiki_pointer()` em `bootstrap_project.py` que:
1. Detecta (ou cria) o `CLAUDE.md` na raiz do projeto alvo
2. Verifica se já tem a seção `## Knowledge Base (wiki/)` — se sim, atualiza; se não, insere
3. Injeta um bloco padronizado com instruções de uso do wiki

**Template do bloco injetado** (agnóstico ao projeto — usa os domínios detectados):

```markdown
## Knowledge Base (wiki/)
<!-- MEMORYGRAPH:START — não edite manualmente, atualizado pelo bootstrap -->
Este projeto tem contexto semântico gerado automaticamente em `wiki/`.

Antes de qualquer tarefa significativa:
1. `wiki/warnings/issues.md` — bugs críticos conhecidos (ler sempre)
2. `wiki/index.md` — mapa de domínios
3. Domínios disponíveis: {lista dos domínios detectados, ex: whatsapp, ai, auth, database}

Use `mcp__memorygraph__contextual_search` com palavras-chave da tarefa para contexto adicional.
Última atualização: {timestamp}
<!-- MEMORYGRAPH:END -->
```

**Arquivo a modificar:** `mcp-server/bootstrap_project.py`  
**Onde chamar:** no final de `bootstrap_project()`, após `save_to_disk()` e `import_to_memorygraph()`

**Validação com cobaia:**  
Rodar `bootstrap_project('/path/faqzap')` → verificar se `faqzap/CLAUDE.md` recebeu o bloco com os domínios corretos (whatsapp, ai, auth, database, ui).

---

### Gap 2 — ingest_engine extrai eventos, não invariantes
**Impacto: ALTO | Esforço: 2-3h**

**Problema no sistema:**  
`GitAnalyzer._parse_commit()` classifica commits em tipos: `decision`, `pattern`, `warning`, `context`. O tipo `pattern` captura fixes históricos ("este bug foi corrigido") mas **não extrai a regra prescritiva** que fica válida depois do fix ("esta invariante deve ser mantida").

Claude Code precisa de regras ativas, não só registros históricos.

**O que o sistema precisa fazer:**

1. **Novo tipo de memory: `invariant`**  
   Adicionar em `GitAnalyzer.commit_type_map` e no `Memory` dataclass.

2. **Heurística de extração** em `GitAnalyzer._parse_commit()`:  
   Commits `fix:` com corpo que contém marcadores de estado correto → tipo `invariant`:
   - Padrões: `"Agora:"`, `"Now:"`, `"Deve:"`, `"SEMPRE"`, `"NUNCA"`, `"antes de"`, `"prevent"`, `"instead of"`
   - Esses commits descrevem a regra que ficou válida — não só o bug que existia

3. **Nova seção no wiki: `rules/{domain}.md`**  
   Adicionar `_generate_rules_pages()` em `wiki_generator.py`:
   - Uma página por domínio que tem memories do tipo `invariant`
   - Formato direto: lista de regras com a justificativa (extraída do corpo do commit)
   - Isso é o que transforma o wiki de "registro" em "guia de trabalho"

**Arquivos a modificar:**
- `mcp-server/ingest_engine.py` → tipo `invariant` + heurística em `_parse_commit()`
- `mcp-server/wiki_generator.py` → método `_generate_rules_pages()` + entrada no `generate()`

**Validação com cobaia:**  
Rodar bootstrap no FaqZap → verificar se `wiki/rules/whatsapp.md` existe e contém regras como "isStopped=true antes de sock.logout()" extraídas automaticamente dos commits.

---

### Gap 3 — Sem hook global que injeta contexto do memorygraph
**Impacto: ALTO | Esforço: 2h**

**Problema no sistema:**  
O MCP `memorygraph` está conectado globalmente. A tool `mcp__memorygraph__contextual_search` existe. Mas não há nenhum mecanismo global que faça Claude Code consultá-la ao iniciar uma tarefa em um projeto bootstrapado.

**O que o sistema precisa fazer:**

Um hook `UserPromptSubmit` **global** (em `~/.claude/settings.json`) com um script que:
1. Detecta se o projeto atual tem `wiki/index.md` (foi bootstrapado)
2. Se sim, extrai palavras-chave do prompt do usuário
3. Consulta `memory.db` diretamente via sqlite (sem overhead MCP) — o arquivo fica em `{project_path}/wiki/memory.db` ou no path padrão do MCP
4. Injeta as top-3 memories mais relevantes como contexto antes da resposta

**Arquitetura:**

```
~/.claude/hooks/memory_context_injector.py   ← script python global
~/.claude/settings.json                      ← registra o hook UserPromptSubmit
```

O script é **agnóstico ao projeto** — detecta o projeto pelo `cwd` e procura o `memory.db` correspondente.

**Alternativa de menor esforço (mas não automática):**  
Atualizar a skill `memory-graph-suggester` para incluir instruções de uso proativo do memorygraph, que seriam injetadas no CLAUDE.md de cada projeto pelo Gap 1.

**Arquivos a criar/modificar:**
- `~/.claude/hooks/memory_context_injector.py` → novo script
- `~/.claude/settings.json` → registrar hook
- `skills/memory-graph-suggester/SKILL.md` → expandir para cobrir uso proativo

**Validação com cobaia:**  
Abrir nova sessão no FaqZap, digitar "preciso corrigir um bug no WhatsApp" → verificar se o hook injeta automaticamente as memories relevantes do domínio whatsapp antes da resposta.

---

### Gap 4 — wiki_generator não produz mapeamento arquivo → domínio
**Impacto: MÉDIO | Esforço: 2h**

**Problema no sistema:**  
`WikiGenerator.save_to_disk()` salva as páginas de conceito mas não gera nenhum índice que permita a Claude Code (ou ao hook do Gap 3) saber "ao editar arquivo X, carregue o domínio Y". A ponte entre código-fonte e wiki não existe.

**O que o sistema precisa fazer:**

Adicionar `_generate_file_map()` em `wiki_generator.py` que produz `wiki/file-map.json`:

```json
{
  "generated_at": "2026-04-13T16:27:02",
  "domains": {
    "whatsapp": {
      "wiki_path": "wiki/concepts/whatsapp.md",
      "rules_path": "wiki/rules/whatsapp.md",
      "file_patterns": ["**/whatsapp/**", "**/*baileys*", "**/*connection*", "**/*socket*"]
    },
    "ai": {
      "wiki_path": "wiki/concepts/ai.md",
      "rules_path": "wiki/rules/ai.md",
      "file_patterns": ["**/llm/**", "**/*openrouter*", "**/*prompt*", "**/*classify*"]
    }
  }
}
```

Os `file_patterns` são derivados dos `_DOMAIN_DEFINITIONS` do `GitAnalyzer` — mesma fonte de verdade, não duplicação.

Esse arquivo é consumido pelo hook do Gap 3 para contextualizar por arquivo aberto, e é referenciado pelo CLAUDE.md injetado no Gap 1.

**Arquivo a modificar:** `mcp-server/wiki_generator.py` → `_generate_file_map()` + chamada em `save_to_disk()`

**Validação com cobaia:**  
Rodar bootstrap no FaqZap → verificar se `wiki/file-map.json` tem os domínios corretos com patterns que cobrem `apps/api/src/services/whatsapp/`.

---

### Gap 5 — Memories não indicam quando foram estabelecidas nem se são recentes
**Impacto: MÉDIO | Esforço: 1-2h**

**Problema no sistema:**  
Memories de tipo `warning` e `invariant` não expõem data de forma legível no markdown. Claude Code não consegue avaliar se uma regra é de 3 meses atrás ou de ontem — o que afeta o quanto pode confiar nela.

Adicionalmente, o sistema não detecta quando uma memory ficou stale (um commit novo refatorou a área e a regra pode ter mudado).

**O que o sistema precisa fazer:**

1. **Data visível no Key Insights** em `wiki_generator.py`:  
   Cada memory listada como Key Insight mostra `*(estabelecido em: {date})*` — o campo já existe em `mem.metadata['date']`, só não é renderizado.

2. **Badge de freshness** no frontmatter das concept pages:  
   Se a memory mais recente do domínio é de > 60 dias, adicionar aviso `⚠️ última atualização há X dias`.

3. **Detecção de stale (mínimo viável):**  
   No `sync_project()`, quando um novo commit modifica a mesma área (mesmo domínio) que uma memory `invariant` existente, marcar essa memory com `potentially_stale=true` e atualizar a página wiki.

**Arquivo a modificar:** `mcp-server/wiki_generator.py` → `_generate_concept_page()` + frontmatter  
**Arquivo a modificar:** `mcp-server/bootstrap_project.py` → `sync_project()` para stale detection

**Validação com cobaia:**  
Simular commit novo no domínio whatsapp → verificar se a memory mais antiga do domínio recebe badge de freshness ou flag stale.

---

## Pendência herdada do Sprint 3

`sync_project()` em `bootstrap_project.py` não chama `import_to_memorygraph()` após o ingest incremental. Isso significa que novos commits são processados no wiki mas não chegam ao memorygraph MCP. Corrigir antes ou junto com os gaps acima — é pré-requisito para o Gap 3 funcionar com dados atualizados.

**Fix:** Adicionar chamada a `import_to_memorygraph()` no final de `sync_project()`, após `generate_incremental()`.

---

## Ordem de execução

```
1. Pendência Sprint 3 (30 min)
   → sync_project chama import_to_memorygraph
   → pré-requisito para Gap 3 funcionar

2. Gap 1 (1h)
   → bootstrap_project injeta CLAUDE.md automaticamente
   → desbloqueia 50% do valor sem precisar de hook

3. Gap 2 (2-3h)
   → tipo invariant + wiki/rules/*.md
   → maior impacto qualitativo

4. Gap 4 (2h)
   → file-map.json gerado pelo bootstrap
   → pré-requisito para Gap 3 completo

5. Gap 3 (2h)
   → hook global UserPromptSubmit
   → fecha o loop: sistema proativo

6. Gap 5 (1-2h)
   → timestamps visíveis + stale detection
   → qualidade de confiança das memories
```

---

## Arquivos do sistema a modificar

| Arquivo | Gaps relacionados |
|---------|------------------|
| `mcp-server/bootstrap_project.py` | Gap 1 (_inject_wiki_pointer), Sprint 3 (sync→memorygraph) |
| `mcp-server/ingest_engine.py` | Gap 2 (tipo invariant + heurística) |
| `mcp-server/wiki_generator.py` | Gap 2 (_generate_rules_pages), Gap 4 (_generate_file_map), Gap 5 (dates) |
| `~/.claude/hooks/memory_context_injector.py` | Gap 3 (novo arquivo) |
| `~/.claude/settings.json` | Gap 3 (registrar hook) |
| `skills/memory-graph-suggester/SKILL.md` | Gap 3 (uso proativo) |

**O faqzap serve apenas para:** rodar `bootstrap_project('/path/faqzap')` após cada mudança e validar visualmente que o output ficou correto.
