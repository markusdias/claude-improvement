# Examples

Templates, seed files e exemplos práticos para o claude-improvement.

---

## Arquivos

### `seed-memories.json`
Memórias base para bootstrap de novos ambientes. Contém contextos de:
- FaqZap (+ multitenant)
- OrchaI
- Hermes
- Firecrawl self-hosted
- claude-improvement (meta)
- Padrões globais (Scout-First Protocol, Multi-Agent Framework, etc.)

**Uso:**
```bash
./scripts/seed-memories.sh
# ou
./scripts/seed-memories.sh -f examples/seed-memories.json
```

### `auto-seed-YYYY-MM-DD.json` (gerado)
Arquivo criado por `./scripts/seed-from-projects.sh` contendo memórias de contexto
geradas automaticamente a partir de projetos detectados em `/Volumes/HDextMacMini/projetos-DEV/`.

Não commitado (ignorado pelo `.gitignore`).

---

## Como criar seus próprios seeds

1. Copie `seed-memories.json` como template
2. Substitua memórias pelas suas
3. Importe via `./scripts/seed-memories.sh -f seu-arquivo.json`

### Estrutura de uma memória

```json
{
  "content": "Texto da memória — pode ter múltiplas linhas, referências, etc.",
  "type": "context|solution|decision|learning|pattern|warning",
  "metadata": {
    "project": "nome-do-projeto",
    "tags": ["tag1", "tag2", "tag3"],
    "source": "origem-da-memoria",
    "confidence": 0.9
  }
}
```

### Tipos de memória

| Tipo | Quando usar |
|------|-------------|
| `context` | Contexto geral de projeto (stack, estrutura) |
| `solution` | Problema resolvido com solução concreta |
| `decision` | Decisão arquitetural com justificativa |
| `learning` | Comportamento descoberto de sistema/lib |
| `pattern` | Padrão reutilizável |
| `warning` | Armadilha ou anti-padrão a evitar |

---

## Templates por uso

### Template: Nova feature de projeto
```json
{
  "content": "PROJETO: nova feature X implementada. Decisão: usar biblioteca Y porque Z. Localização: src/features/x.ts",
  "type": "decision",
  "metadata": {
    "project": "nome-projeto",
    "tags": ["feature", "architecture"]
  }
}
```

### Template: Bug resolvido
```json
{
  "content": "Bug: [descrição]. Causa raiz: [causa]. Fix: [solução]. Localização: [arquivo:linha]",
  "type": "solution",
  "metadata": {
    "project": "nome-projeto",
    "tags": ["bug", "fix", "tecnologia"]
  }
}
```

### Template: Aprendizado
```json
{
  "content": "Aprendi que X library tem comportamento Y inesperado quando Z. Workaround: W",
  "type": "learning",
  "metadata": {
    "project": "global",
    "tags": ["x-library", "gotcha"]
  }
}
```

### Template: Padrão
```json
{
  "content": "Padrão observado: sempre que X, fazer Y. Motivo: Z. Exemplos: A, B, C",
  "type": "pattern",
  "metadata": {
    "project": "global",
    "tags": ["pattern", "best-practice"]
  }
}
```

### Template: Warning
```json
{
  "content": "CUIDADO: não fazer X porque causa Y. Aprendemos na ocasião Z.",
  "type": "warning",
  "metadata": {
    "project": "nome-projeto",
    "tags": ["anti-pattern", "gotcha"]
  }
}
```

---

## Import manual

Se os scripts falharem, use Claude Code diretamente:

```
# Em sessão Claude Code ativa
# Abrir o arquivo JSON
# Para cada memória, chamar:
store_memory(
  content="...",
  type="...",
  metadata={...}
)
```

---

**Veja também:**
- `docs/INTEGRATION_GUIDE.md` — como usar as memórias no dia-a-dia
- `docs/ARCHITECTURE.md` — modelo de dados completo
