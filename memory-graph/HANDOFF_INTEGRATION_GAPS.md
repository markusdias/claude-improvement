# Handoff — Integração Ativa do Sistema de Memória

**Data:** 2026-04-13  
**Commit atual:** 2752a85  
**Contexto:** Wiki de qualidade resolvido. O problema agora é diferente: o sistema existe mas não está integrado ao fluxo real de trabalho do Claude Code.

---

## Diagnóstico central

O sistema foi construído de trás para frente:

```
[Infraestrutura MCP] ✅  →  [Bootstrap/Sync] ✅  →  [Qualidade do wiki] ✅
                                                              ↓
                                                   [Consumo ativo] ❌ MISSING
```

**48 memories no memorygraph. Wiki com domínios corretos. Claude Code nunca olha para isso.**

A razão: não existe nenhum mecanismo que ligue "iniciar tarefa" → "carregar contexto relevante". O sistema é passivo. Claude Code só usa o wiki/memorygraph se o usuário pedir explicitamente.

---

## Os 5 gaps, ordenados por impacto/esforço

---

### Gap 1 — CLAUDE.md do FaqZap não aponta para o wiki
**Impacto: CRÍTICO | Esforço: 15 min**

O `faqzap/CLAUDE.md` existe e é bom (tem Pitfalls, stack, portas) mas não menciona `wiki/`. Claude Code nunca vai lá.

**O que precisa:**

Adicionar seção no `faqzap/CLAUDE.md` (dentro do bloco HERMES_CONTEXT, antes de "Fonte da verdade"):

```markdown
## Memória do Projeto (wiki/)

O projeto tem um wiki gerado automaticamente em `wiki/`. Antes de qualquer tarefa significativa:

1. `wiki/warnings/issues.md` — bugs conhecidos a NÃO repetir (leitura obrigatória)
2. `wiki/index.md` — mapa de domínios (orientação rápida)
3. Se mexendo em WhatsApp: `wiki/concepts/whatsapp.md` primeiro
4. Se mexendo em AI/LLM: `wiki/concepts/ai.md` primeiro
5. Se adicionando dependência: `wiki/entities/tech-stack.md`

O wiki é atualizado automaticamente a cada push (via sync_project).
```

**Arquivo a editar:** `/Volumes/HDextMacMini/projetos-DEV/faqzap/CLAUDE.md`  
**Inserir:** após `## Overview`, antes de `## Stack v1`

---

### Gap 2 — Wiki tem histórico, não tem invariantes prescritivas
**Impacto: ALTO | Esforço: 2-3h**

**Problema raiz:**  
Memories de tipo `pattern` descrevem eventos passados: *"fix: isStopped=true antes do logout"*.  
Claude Code precisa de regras ativas: *"SEMPRE sete isStopped=true antes de sock.logout()"*.

A diferença: histórico informa, regra previne.

**O que precisa:**

1. **Novo tipo de memory:** `invariant` — regras que descrevem o estado correto atual do sistema, extraídas dos fixes mais críticos.

2. **Nova seção no wiki:** `rules/{domain}.md` — gerada pelo `wiki_generator.py` a partir de memories do tipo `invariant`.

3. **Extração automática:** no `GitAnalyzer._parse_commit()`, além de detectar warnings, detectar padrões que estabelecem invariantes. Heurística: commits `fix:` com body que descreve o estado CORRETO (contém "Agora:", "Deve:", "Sempre:", "NUNCA") → tipo `invariant`.

**Exemplos do que deveria estar em `rules/whatsapp.md`:**
```
- SEMPRE usar originalJid em toda a cadeia de envio
  → Contatos @lid têm JID diferente de @s.whatsapp.net. Reconstruir quebra delivery silenciosamente.
  
- isStopped=true ANTES de sock.logout()
  → Caso contrário, o handler interpreta 401 como logout remoto e dispara reconnect indesejado.

- seedDefaultRules roda no boot, não dentro de initWhatsApp()
  → Usuário sem sessão salva nunca recebe as regras padrão se isso estiver dentro do fluxo WhatsApp.

- WhatsApp DEVE estar conectado antes de processar pendentes
  → throw explícito (não return silencioso) quando WA desconectado. AnswerModal mostra erro real.
```

**Arquivos a modificar:**
- `mcp-server/ingest_engine.py` → adicionar tipo `invariant` + lógica de extração
- `mcp-server/wiki_generator.py` → `_generate_rules_pages()` — novo método, gera `rules/*.md`

---

### Gap 3 — Sem hook pré-tarefa que consulta memorygraph
**Impacto: ALTO | Esforço: 1-2h**

**Problema:** O MCP `memorygraph` está conectado. A tool `mcp__memorygraph__contextual_search` existe. Mas ninguém a chama automaticamente ao iniciar uma tarefa.

**O que precisa:**

Um hook `UserPromptSubmit` que, ao detectar intenção de edição em domínio específico, injeta automaticamente as memories mais relevantes do memorygraph no contexto.

**Estratégia de implementação:**

```bash
# Hook em ~/.claude/settings.json
{
  "hooks": {
    "UserPromptSubmit": [{
      "matcher": ".*",
      "hooks": [{
        "type": "command",
        "command": "python3 ~/.claude/hooks/memory_context_injector.py \"$CLAUDE_PROMPT\""
      }]
    }]
  }
}
```

O script `memory_context_injector.py`:
1. Recebe o prompt do usuário
2. Detecta palavras-chave de domínio (whatsapp, llm, prisma, auth, deploy)
3. Consulta `memorygraph` via sqlite diretamente (sem MCP — mais simples) em `memory.db`
4. Retorna as top-3 memories relevantes como contexto adicional no início da resposta

**Referência:** O `memory.db` fica em `mcp-server/memory.db`. O schema já existe (tabelas `memories`, `relationships`).

**Alternativa mais simples (fallback):** Uma instrução no CLAUDE.md do FaqZap que diz:
> "Ao iniciar qualquer tarefa, consulte memorygraph com `mcp__memorygraph__contextual_search` usando as palavras-chave da tarefa"

Isso não é automático mas treina o comportamento.

---

### Gap 4 — Sem mapeamento arquivo → domínio wiki
**Impacto: MÉDIO | Esforço: 2-3h**

**Problema:** Claude Code sabe que existe `wiki/concepts/whatsapp.md` mas não sabe que ao editar `apps/api/src/services/whatsapp/connection.service.ts` ele deveria ler esse conceito primeiro. A ponte arquivo→domínio não existe.

**O que precisa:**

Um arquivo `wiki/file-map.json` gerado pelo bootstrap, mapeando padrões de path → domínio wiki:

```json
{
  "file_patterns": {
    "whatsapp": ["**/whatsapp/**", "**/baileys/**", "**/*socket*", "**/*connection*"],
    "ai": ["**/llm/**", "**/openrouter/**", "**/prompt*", "**/classify*"],
    "auth": ["**/auth/**", "**/session*", "**/jwt*", "**/middleware*"],
    "database": ["**/prisma/**", "**/*.prisma", "**/migration*"],
    "ui": ["apps/web/**"]
  },
  "domain_wiki_path": {
    "whatsapp": "wiki/concepts/whatsapp.md",
    "ai": "wiki/concepts/ai.md",
    "auth": "wiki/concepts/auth.md",
    "database": "wiki/concepts/database.md",
    "ui": "wiki/concepts/ui.md"
  }
}
```

O `CLAUDE.md` do projeto referenciaria esse arquivo:
> "Antes de editar um arquivo, consulte `wiki/file-map.json` para ver qual conceito wiki carregar"

**Como gerar:** Adicionar `_generate_file_map()` no `wiki_generator.py` usando os mesmos `_DOMAIN_DEFINITIONS` do `GitAnalyzer` para inferir os padrões de path.

---

### Gap 5 — Wiki mistura eventos históricos com estado atual
**Impacto: MÉDIO | Esforço: 3-4h**

**Problema:** Um memory de tipo `pattern` pode ser:
- A: *"Antes: X era errado. Agora: Y está correto."* (estado atual conhecido)
- B: *"Este bug foi corrigido"* (evento, sem implicação sobre estado atual)

Claude Code não consegue distinguir. Ele não sabe se `isStopped=true` é algo que ainda existe no código ou foi refatorado depois.

**O que precisa:**

1. **Campo `is_stale`** nas memories — quando um sync detecta que um commit mais novo refatorou a área, marcar a memory anterior como potencialmente stale.

2. **Seção "Verified Current" no wiki** — memories com alta confiança E data recente (últimos 30 dias) ficam numa seção separada de "O que é verdade agora" vs "Histórico de decisões".

3. **Validação cruzada simples:** para memories de tipo `warning` e `invariant`, adicionar uma linha indicando o commit que estabeleceu a regra E a data. Claude Code pode avaliar se é recente o suficiente para confiar.

**Mínimo viável:** Adicionar `date` visível no frontmatter de cada concept page e no header de cada Key Insight. Hoje a data existe nos metadados mas não aparece no markdown.

---

## O que NÃO fazer

- **Não reescrever o sistema de bootstrap** — funciona, a qualidade do wiki está boa agora
- **Não criar nova infraestrutura MCP** — o memorygraph MCP já está conectado e tem as tools certas
- **Não tentar resolver todos os gaps ao mesmo tempo** — fazer Gap 1 já desbloqueia 50% do valor
- **Não esquecer o sync_project** — ainda não chama `import_to_memorygraph()` após ingest incremental (ver HANDOFF_SPRINT_3.md)

---

## Ordem de execução recomendada

```
Sessão próxima:
  1. Gap 1 (15 min)  — CLAUDE.md faqzap + wiki pointer
     → Imediatamente útil, zero risco

  2. Gap 3 simples (30 min) — Instrução no CLAUDE.md para usar memorygraph proativamente
     → Não precisa de hook, só instrução bem escrita

  3. Gap 2 (2h) — Invariantes + rules/*.md no wiki
     → Maior impacto qualitativo no conteúdo

  Sessões futuras (quando os acima estiverem validados):
  4. Gap 4 — file-map.json
  5. Gap 5 — timestamps visíveis + is_stale
  6. Gap 3 completo — hook automático UserPromptSubmit
```

---

## Contexto de arquivos relevantes

| Arquivo | Propósito |
|---------|-----------|
| `/Volumes/HDextMacMini/projetos-DEV/faqzap/CLAUDE.md` | CLAUDE.md do projeto — editar para Gap 1 |
| `/Volumes/HDextMacMini/projetos-DEV/faqzap/wiki/` | Wiki gerado — referência para validação |
| `mcp-server/ingest_engine.py` | GitAnalyzer._parse_commit() — editar para Gap 2 (tipo invariant) |
| `mcp-server/wiki_generator.py` | Adicionar _generate_rules_pages() — Gap 2 |
| `mcp-server/memory.db` | SQLite com 48 memories — consultar direto para Gap 3 |
| `~/.claude/skills/memory-graph-suggester/SKILL.md` | Skill existente — pode ser expandida para Gap 3 |
| `~/.claude/settings.json` | Hooks do Claude Code — Gap 3 completo |

---

## Como validar após cada gap

**Gap 1:** Abrir nova sessão no FaqZap e verificar se Claude Code menciona o wiki espontaneamente ao receber uma tarefa de bug.

**Gap 2:** Rodar bootstrap e checar se `wiki/rules/whatsapp.md` existe com pelo menos 3 invariantes extraídas.

**Gap 3 (simples):** Pedir ao Claude Code para corrigir um bug de WhatsApp sem mencionar o wiki — verificar se ele consulta o memorygraph por iniciativa.

**Gap 4:** Perguntar ao Claude Code "o que devo saber antes de editar connection.service.ts?" — verificar se ele usa o file-map.

**Gap 5:** Comparar data do memory mais antigo vs data atual — verificar se ficou visível no markdown do wiki.
