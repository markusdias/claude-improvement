# Integration Guide

**How to use claude-improvement in your daily workflow.**

---

## Quick Start (30 seconds)

Assuming you've already run `./mcp-configs/install.sh` and `./scripts/install-to-claude.sh`:

1. **Restart Claude Code**
2. **Start a new session in any project**
3. **Use MemoryGraph tools directly:**
   ```
   recall_memories("what I was working on last week")
   store_memory(content="new decision about X", type="decision", project="faqzap")
   ```

That's it. Claude Code auto-discovers the skills in `~/.claude/skills/` and uses them contextually.

---

## Integration Patterns

### Pattern 1: Start of Session

When you begin work on a project, trigger context loading:

```
Você: "Vou trabalhar no FaqZap hoje"

Claude (using memory-orchestrator):
  1. Checks MCP health (memory-graph-suggester)
  2. Runs recall_memories("faqzap contexto stack decisões recentes")
  3. Reports: "Contexto carregado: 5 memórias relevantes"
  4. Shows brief summary of recent decisions, bugs, stack info
```

### Pattern 2: Debugging Recurring Issue

Before suggesting solutions, check if it was solved before:

```
Você: "O bug de sessão Baileys voltou"

Claude:
  1. recall_memories("baileys sessão crash solução")
  2. Found: solução de 2026-03-15 (restart a cada 6h)
  3. Found: cause from 2026-02-20 (heartbeat missing)
  4. Suggests verification steps based on past findings
```

### Pattern 3: Architecture Decision

Reference prior decisions to maintain consistency:

```
Você: "Devo usar Redis ou SQLite pra sessões?"

Claude:
  1. search_memories("redis sqlite decisão sessão", type="decision")
  2. Found: decisão em análise (2026-04-01)
  3. Found: contexto (SQLite ok até 100 usuários)
  4. Presents decision trade-offs with historical context
```

### Pattern 4: Learning from Sessions

After solving something non-obvious, store for future:

```
Você: "Ok, resolvemos o problema. Era timeout de 30s no nginx."

Claude:
  1. store_memory(
       content="Timeout nginx de 30s causa queda de sessão WhatsApp. Fix: aumentar para 120s em nginx.conf linha 42",
       type="solution",
       metadata={"project": "faqzap", "tags": ["nginx", "whatsapp", "timeout"]}
     )
  2. create_relationship to existing "whatsapp timeout" memory (type: solution)
```

---

## Integration with Existing Projects

### FaqZap

**Recommended workflow:**

1. **First time only:**
   ```bash
   ./scripts/seed-from-projects.sh  # auto-creates context memory
   ```

2. **Per session:**
   - Session start: ask for context (`"contexto do FaqZap"`)
   - Each resolved bug: store as `type: solution`
   - Each decision: store as `type: decision`

**Example memories to have:**
- Context: "FaqZap stack: WhatsApp + Baileys + SQLite + Next.js, porta 3003, admin/FaqZap2026"
- Pattern: "FaqZap: fator moleza - 2 passos viram 1, bot humanizado"
- Warning: "FaqZap: nunca surpreender usuário com automação não-autorizada"

### OrchaI

**Recommended workflow:**

1. Create context memory on first use
2. Store architectural decisions as they happen
3. Store agent patterns for reuse

### Any Other Project

The system is **agnostic** — works with any project. Just:
1. Run `./scripts/seed-from-projects.sh` to auto-detect
2. Or manually: start session in project dir and use `store_memory(project="project-name")`

---

## Using the Skills Directly

### memory-graph-suggester

**When:** Any time you want to verify MCP status.

**How:**
```
Você: "O memorygraph tá rodando?"

Claude uses memory-graph-suggester to check and report status.
```

### semantic-search-agent

**When:** Need to recall something from prior sessions.

**How:**
```
Você: "O que aprendemos sobre performance do Baileys?"

Claude uses semantic-search-agent to run recall_memories with relevance scoring.
```

**Tips for better queries:**
- Add project name: "faqzap" + topic
- Add technology: "baileys" + "performance"
- Add intent: "solução" + topic (filters by type=solution)

### memory-audit-validator

**When:** Weekly review, or when results seem stale/irrelevant.

**How:**
```
Você: "Roda a auditoria de memórias"

Claude uses memory-audit-validator to generate a health report.
```

**Output:** Total memories, quality distribution, obsolete items, cleanup suggestions.

---

## Using Scripts

### Daily
- **Quick status:** `./scripts/status.sh --short`

### Weekly (Friday)
- **Full report:** `./scripts/weekly-report.sh`
- **Benchmark:** `./scripts/benchmark.sh`

### Monthly
- **Full status:** `./scripts/status.sh`
- **Backup:** `./scripts/backup-memory.sh`
- **Audit:** Use `memory-audit-validator` skill in Claude Code

### On Setup / New Machine
```bash
git clone https://github.com/markusdias/claude-improvement
cd claude-improvement
./mcp-configs/install.sh
./scripts/install-to-claude.sh
./scripts/seed-memories.sh
./scripts/status.sh  # verify
```

---

## Anti-Patterns (Don't Do This)

### ❌ Don't: Store trivia

```
store_memory(content="corrigi typo em linha 42")
```

Memory should be about **learnings, decisions, patterns, warnings** — not every action.

### ❌ Don't: Store duplicates

Search first, then store:

```
recall_memories("similar topic")  # check first
# only if nothing found:
store_memory(...)
```

### ❌ Don't: Store secrets

```
store_memory(content="DB password: abc123")  # NEVER
```

Credentials belong in env vars, not memory.

### ❌ Don't: Bypass the orchestrator

Don't manually call MCP tools constantly. Let `memory-orchestrator` decide when.

---

## Integration with Other Tools

### Git

Commit references can link to memories:

```
git commit -m "fix: nginx timeout (memory: sol_abc123)"
```

Then `recall_memories("nginx timeout")` finds both git log and memory context.

### CI/CD

Not recommended — memories are user-local, not CI-shared. Keep CI stateless.

### Notion / Obsidian

Memory graph is separate from your notes. Memories are **working memory for Claude**, notes are **reference docs for you**. Don't duplicate.

**If you need shared context:** export memory as JSON and review in Obsidian. See `./scripts/backup-memory.sh`.

---

## Troubleshooting

### Claude doesn't seem to use memory

**Diagnose:**
```bash
./scripts/status.sh
```

**Common causes:**
1. Skills not installed globally → `./scripts/install-to-claude.sh`
2. Claude Code not restarted after install → restart
3. MCP not connected → `claude mcp list | grep memorygraph`
4. No memories yet → `./scripts/seed-memories.sh`

### Search returns irrelevant results

**Diagnose:**
- Query too broad? Add project/tech filters
- Memories too generic? Add tags/context
- Decay not applied? Run `memory-audit-validator`

### Performance degradation

**Diagnose:**
```bash
./scripts/benchmark.sh
```

**Thresholds:**
- >50ms search latency → upgrade to Neo4j (Phase 2)
- >10MB DB size → run audit, cleanup

---

## Advanced: Customization

### Custom seed memories

Edit `examples/seed-memories.json` or create your own:

```json
{
  "version": "1.0",
  "memories": [
    {
      "content": "My project X is...",
      "type": "context",
      "metadata": { "project": "my-project", "tags": [...] }
    }
  ]
}
```

Then: `./scripts/seed-memories.sh -f my-custom-seeds.json`

### Custom agents

Create new agents in `agents/my-agent.md` following the `memory-orchestrator` template. Then reinstall:

```bash
./scripts/install-to-claude.sh
```

### Custom skills

Create new skills in `skills/my-skill/SKILL.md`. Follow existing skill templates for frontmatter and structure.

---

## Summary: Daily Workflow

```
1. Start Claude Code in any project
2. Work normally — memory happens automatically
3. When solving something interesting → mention it, Claude stores
4. When recalling past work → ask, Claude searches
5. Friday: run ./scripts/weekly-report.sh for review
6. Monthly: ./scripts/backup-memory.sh
```

**That's it.** The system is designed to be invisible 90% of the time.

---

**Questions?** Check:
- `docs/ARCHITECTURE.md` — how it works
- `docs/PERFORMANCE.md` — benchmarks and optimization
- `docs/INSTALLATION.md` — installation details
- `README.md` — quick overview
